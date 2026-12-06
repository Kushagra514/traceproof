"""TraceProof API.  Run:  cd backend && ../.venv/bin/uvicorn app:app --port 8000
POST /investigate {"mode":"live"|"fixture"|"replay","name":"F08","ai":true} -> {"id"}
GET  /stream/{id}      SSE, one contract event per message (replays from the start, so late joiners see everything)
POST /approve/{id}     {"fix":"f1","decision":"approved"|"rejected"}   <- the ONLY write path
GET  /topology/stream  live service map every 5 s
POST /inject/{fault}, POST /reset   demo mode only (DEMO_MODE=1)"""
from __future__ import annotations

import asyncio
import json
import os
import pathlib
import subprocess
import threading
import time
import uuid
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

import postmortem
import remediate
import store
from agent import investigate
from collect.bundle import Replay, load
from collect.kube import Kube
from narrow import narrow
from topology import topology

ROOT = pathlib.Path(__file__).resolve().parent.parent
READER = os.environ.get("READER_KUBECONFIG") or (str(ROOT / ".kube" / "reader.kubeconfig") if (ROOT / ".kube" / "reader.kubeconfig").exists() else None)
DEMO = os.environ.get("DEMO_MODE") == "1"

app = FastAPI(title="TraceProof")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
RUN: dict[str, dict] = {}  # id -> {events:[], done:bool, fixes:{id: fix}, mode, src}


class Req(BaseModel):
    mode: str = "live"
    name: str = "F08"
    ai: bool = True


class Decision(BaseModel):
    fix: str
    decision: str


def _hhmmss():
    return datetime.now(timezone.utc).strftime("%H:%M:%S")


def _emit(run_id: str, ev: dict):
    RUN[run_id]["events"].append(ev)
    store.append(run_id, ev)


def _work(run_id: str, req: Req):
    r = RUN[run_id]
    t0 = time.time()
    try:
        if req.mode == "replay":
            for line in (ROOT / "fixtures" / "runs" / f"{req.name}.jsonl").read_text().splitlines():
                _emit(run_id, json.loads(line))
                time.sleep(0.6)
            return
        src = Replay(load(str(ROOT / "fixtures" / f"{req.name}.json.gz"))) if req.mode == "fixture" else Kube(kubeconfig=READER)
        r["src"] = src
        cause = None
        for ev in investigate(src, use_ai=req.ai):
            _emit(run_id, ev)
            if ev["type"] == "verdict" and ev.get("cause") and ev.get("service"):
                cause = ev
        if cause:
            chk = next(e for e in r["events"] if e["type"] == "hypothesis" and e["id"] == cause["cause"])["check"]
            fix = remediate.plan(chk, cause["service"])
            if fix:
                r["fixes"]["f1"] = fix
                if req.mode == "live":
                    d = remediate.dry_run(fix)
                else:
                    d = {"cmd": " ".join(["kubectl"] + fix["args"]), "dry_run": "(fixture mode: not sent to a cluster)", "ok": True}
                _emit(run_id, {"type": "fix_proposed", "ts": _hhmmss(), "id": "f1", "title": fix["title"], "cmd": d["cmd"], "dry_run": d["dry_run"], "dry_run_ok": d["ok"]})
        store.record_end(run_id, cause["cause"] if cause else None, time.time() - t0)
    except Exception as ex:
        _emit(run_id, {"type": "stage", "ts": _hhmmss(), "name": "error", "text": f"{type(ex).__name__}: {ex}"})
    finally:
        r["done"] = True


@app.post("/investigate")
def start(req: Req):
    run_id = f"{req.name}-{uuid.uuid4().hex[:6]}"
    RUN[run_id] = {"events": [], "done": False, "fixes": {}, "mode": req.mode}
    store.record_start(run_id, req.mode, req.name, _hhmmss())
    threading.Thread(target=_work, args=(run_id, req), daemon=True).start()
    return {"id": run_id}


@app.get("/stream/{run_id}")
async def stream(run_id: str):
    if run_id not in RUN:
        raise HTTPException(404)

    async def gen():
        i = 0
        while True:
            r = RUN[run_id]
            while i < len(r["events"]):
                yield {"data": json.dumps(r["events"][i])}
                i += 1
            if r["done"] and i >= len(r["events"]):
                yield {"event": "end", "data": "{}"}
                return
            await asyncio.sleep(0.2)

    return EventSourceResponse(gen())


@app.post("/approve/{run_id}")
def approve(run_id: str, d: Decision):
    r = RUN.get(run_id)
    if not r or d.fix not in r["fixes"]:
        raise HTTPException(404, "no such proposal")  # clients can only approve what the server proposed
    if d.decision not in ("approved", "rejected"):
        raise HTTPException(400)
    fix = r["fixes"].pop(d.fix)
    if r["mode"] == "live":
        out = remediate.execute(fix, d.decision)
    else:
        remediate.audit("decision", title=fix["title"], decision=d.decision, by="human", note="fixture mode, nothing executed")
        out = {"executed": False, "output": "fixture mode: nothing executed"}
    _emit(run_id, {"type": "fix_decision", "ts": _hhmmss(), "id": d.fix, "decision": d.decision, "by": "human", "output": out["output"]})
    if r["mode"] == "live" and out["executed"]:
        r["done"] = False  # keep streams open until the post-fix topology arrives
        threading.Thread(target=_after_fix, args=(run_id,), daemon=True).start()
    return out


def _after_fix(run_id: str):
    """Re-read the cluster (last 30 s of logs) every 10 s until nothing is red, max ~90 s; the map turns green."""
    k = Kube(kubeconfig=READER)
    for _ in range(9):
        time.sleep(10)
        t = topology(narrow(k, since="30s"), None, _hhmmss())
        _emit(run_id, t)
        if all(n["state"] == "ok" for n in t["nodes"]):
            break
    RUN[run_id]["done"] = True


@app.get("/topology/stream")
async def topo_stream():
    async def gen():
        k = Kube(kubeconfig=READER)
        while True:
            yield {"data": json.dumps(await asyncio.to_thread(lambda: topology(narrow(k, since="1m"), None, _hhmmss())))}
            await asyncio.sleep(5)

    return EventSourceResponse(gen())


@app.get("/postmortem/{run_id}")
def get_postmortem(run_id: str):
    r = RUN.get(run_id)
    if not r:
        raise HTTPException(404)
    return {"markdown": postmortem.build(r["events"])}


@app.get("/bench/latest")
def bench_latest():
    f = ROOT / "bench" / "results" / "latest.json"
    if not f.exists():
        raise HTTPException(404, "run bench/run.py first")
    return json.loads(f.read_text())


@app.get("/runs")
def runs():
    return store.list_runs()


@app.get("/fixtures")
def fixtures():
    return sorted(p.name.removesuffix(".json.gz") for p in (ROOT / "fixtures").glob("*.json.gz"))


def _demo_only():
    if not DEMO:
        raise HTTPException(403, "set DEMO_MODE=1 to inject faults")


@app.post("/inject/{fault}")
def inject(fault: str):
    _demo_only()
    f = ROOT / "faults" / f"{fault}.sh"
    if not f.exists() or "/" in fault:
        raise HTTPException(404)
    p = subprocess.run([str(f)], capture_output=True, text=True, timeout=60)
    remediate.audit("inject", fault=fault, rc=p.returncode)
    return {"ok": p.returncode == 0, "output": p.stdout + p.stderr}


@app.post("/reset")
def reset():
    _demo_only()
    p = subprocess.run([str(ROOT / "faults" / "reset.sh")], capture_output=True, text=True, timeout=300)
    remediate.audit("reset", rc=p.returncode)
    return {"ok": p.returncode == 0, "output": p.stdout[-300:]}

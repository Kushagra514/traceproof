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

import random
import shlex

import yaml

import guard as guard_mod
import verify as verify_mod
from collect.changes import Watcher
from probe import PROBE_URL, Probe, journey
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
LAST_INJECT: dict = {}     # {"fault": "F07", "at": epoch}  set by /inject; revealed after the verdict (judge mode)
TRUTH = {**yaml.safe_load((ROOT / "faults" / "faults.yaml").read_text()), **yaml.safe_load((ROOT / "faults" / "variants.yaml").read_text())}
# Faults a judge can be given at random: visible, one-step (not the two-stage decoys, not the ones that break nothing).
RANDOM_POOL = [f for f, t in TRUTH.items() if f not in ("F12", "V10") and not t.get("no_effect")]


class Req(BaseModel):
    mode: str = "live"
    name: str = "F08"
    ai: bool = True
    probe: dict | None = None  # set when the synthetic probe started this run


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
        pf = 0
        if req.probe:
            pf = req.probe.get("fails", 0)
            _emit(run_id, {"type": "alert", "ts": _hhmmss(), "title": f"Shop page {req.probe.get('path')} returned {req.probe.get('status') or 'no answer'} ({pf} checks in a row). Investigation started by itself.",
                           "service": "frontend", "err": 1.0, "source": "synthetic probe"})
        probe_now = None
        if req.mode == "live":  # is a customer hurting right now? splits "outage cause" from "risk"
            try:
                probe_now = req.probe if req.probe and req.probe.get("ok") is False else journey()
            except Exception:
                probe_now = None
        for ev in investigate(src, use_ai=req.ai, probe_failures=pf, probe=probe_now):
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
        r["cause_service"] = cause["service"] if cause else None
        if req.mode == "live" and LAST_INJECT and time.time() - LAST_INJECT["at"] < 3600:  # judge mode: reveal what was injected
            t = TRUTH.get(LAST_INJECT["fault"], {})
            named = cause["service"] if cause else None
            _emit(run_id, {"type": "reveal", "ts": _hhmmss(), "fault": LAST_INJECT["fault"], "expected": t.get("service"), "named": named, "match": named == t.get("service")})
            LAST_INJECT.clear()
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
    svc = RUN[run_id].get("cause_service")
    healthy = False
    for _ in range(9):
        time.sleep(10)
        t = topology(narrow(k, since="30s"), None, _hhmmss())
        _emit(run_id, t)
        if all(n["state"] == "ok" for n in t["nodes"]):
            healthy = True
            break
    # "Proven by the fix": the cause is only called proven if undoing it made the errors stop.
    _emit(run_id, {"type": "proof_of_fix", "ts": _hhmmss(), "proven": healthy, "service": svc,
                   "text": (f"Errors stopped after the fix to {svc}: the cause is proven, not just correlated." if healthy
                            else f"Errors are still present after the fix to {svc}: this was not the whole cause. Investigate again.")})
    remediate.audit("proof_of_fix", service=svc, proven=healthy)
    RUN[run_id]["done"] = True


class VerifyReq(BaseModel):
    cmd: str
    excerpt: str = ""
    highlight: str = ""


@app.post("/verify")
def verify_now(req: VerifyReq):
    """Re-run one evidence command live with the read-only account and check the cited fact is still there."""
    if len(req.cmd) > 400:
        raise HTTPException(400, "command too long")
    res = verify_mod.verify(Kube(kubeconfig=READER), req.cmd, req.excerpt, req.highlight)
    remediate.audit("verify", cmd=req.cmd, status=res["status"])
    return res


# ---- Synthetic probe: the incident starts itself -------------------------------------------------
AUTO: dict = {"runs": []}  # run ids started by the probe, newest last


def _auto_start(fails: int, last: dict):
    if any(not r["done"] for r in RUN.values() if r.get("mode") == "live"):
        return  # one live investigation at a time
    res = start(Req(mode="live", name="auto", ai=os.environ.get("AUTO_AI", "1") == "1", probe={**last, "fails": fails}))
    AUTO["runs"].append(res["id"])
    remediate.audit("auto_investigation", run=res["id"], probe=last)


PROBE = Probe(_auto_start)
if os.environ.get("AUTO_PROBE") == "1":
    PROBE.start()


class ProbeReq(BaseModel):
    on: bool


@app.post("/probe")
def probe_toggle(req: ProbeReq):
    PROBE.start() if req.on else PROBE.stop()
    return {"enabled": PROBE.enabled}


@app.get("/auto/stream")
async def auto_stream():
    """Every 2 s: the probe's last result; and {run_id} whenever the probe starts an investigation."""
    async def gen():
        seen = len(AUTO["runs"])
        while True:
            while seen < len(AUTO["runs"]):
                yield {"data": json.dumps({"type": "auto_run", "run_id": AUTO["runs"][seen]})}
                seen += 1
            yield {"data": json.dumps({"type": "probe", "enabled": PROBE.enabled, "url": PROBE_URL, "fails": PROBE.fails, **PROBE.last})}
            await asyncio.sleep(2)

    return EventSourceResponse(gen())


# ---- Live change watcher: every change, judged by Guard the moment it appears -------------------------
WATCHER = Watcher(Kube(kubeconfig=READER), guard_mod.guard,
                  on_change=lambda ev: remediate.audit("change_seen", service=ev["service"], what=ev["what"], risk=ev["risk"]) if ev["risk"] != "ok" else None)
if os.environ.get("CHANGE_WATCH", "1") == "1":
    WATCHER.start()


@app.get("/changes/stream")
async def changes_stream():
    """The last 20 changes, then each new one as it is seen (every ~3 s)."""
    async def gen():
        seen = max(0, len(WATCHER.events) - 20)
        while True:
            while seen < len(WATCHER.events):
                yield {"data": json.dumps(WATCHER.events[seen])}
                seen += 1
            await asyncio.sleep(1)

    return EventSourceResponse(gen())


@app.get("/topology/stream")
async def topo_stream():
    async def gen():
        k = Kube(kubeconfig=READER)
        while True:
            pre = await asyncio.to_thread(k.run, "get", "pods", "-o", "json")
            if pre.rc != 0:  # don't paint an unreadable cluster green
                yield {"data": json.dumps({"nodes": [], "edges": [], "ts": _hhmmss(), "error": "Cannot read the cluster. Renew the read-only login (cluster/reader-kubeconfig.sh)."})}
            else:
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
    out = json.loads(f.read_text())
    b = f.parent / "blind.json"
    out["blind"] = json.loads(b.read_text()) if b.exists() else None
    rounds = sorted(f.parent.glob("blind-r[0-9].json"))
    out["blind_rounds"] = [json.loads(f.read_text()) for f in rounds]
    rs = sorted(f.parent.glob("blind-r[0-9]-rescore.json"))
    out["blind_rescores"] = [json.loads(f.read_text()) for f in rs]
    out["blind_ai"] = [json.loads(f.read_text()) for f in sorted(f.parent.glob("blind-r[0-9]-ai.json"))]
    return out


@app.get("/runs")
def runs():
    return store.list_runs()


@app.get("/fixtures")
def fixtures():
    return sorted(p.name.removesuffix(".json.gz") for p in (ROOT / "fixtures").glob("*.json.gz"))


def _demo_only():
    if not DEMO:
        raise HTTPException(403, "set DEMO_MODE=1 to inject faults")


def _run_fault(fault: str) -> dict:
    if "/" in fault or fault not in TRUTH and fault != "F12":
        raise HTTPException(404)
    f = ROOT / "faults" / f"{fault}.sh"
    if not f.exists():
        f = ROOT / "faults" / "variants" / f"{fault}.sh"
    if not f.exists():
        raise HTTPException(404)
    p = subprocess.run([str(f)], capture_output=True, text=True, timeout=60)
    remediate.audit("inject", fault=fault, rc=p.returncode)
    LAST_INJECT.clear()
    LAST_INJECT.update({"fault": fault, "at": time.time()})
    return {"ok": p.returncode == 0, "output": p.stdout + p.stderr}


@app.post("/inject/random")
def inject_random():
    """Judge mode: break the shop in a way nobody (including the presenter) is told. Revealed after the verdict."""
    _demo_only()
    fault = random.choice(RANDOM_POOL)
    r = _run_fault(fault)
    return {"ok": r["ok"], "hidden": True, "wait_seconds": 45}


@app.post("/inject/{fault}")
def inject(fault: str):
    _demo_only()
    return _run_fault(fault)


@app.get("/faults")
def faults():
    """What can be injected by name (no hints about the cause)."""
    return {"pool": len(RANDOM_POOL), "named": sorted(TRUTH)}


class GuardReq(BaseModel):
    command: str
    mode: str = "live"   # live | fixture


@app.post("/guard")
def guard_check(req: GuardReq):
    """Judge a kubectl change BEFORE it is applied. Read-only: it never applies anything."""
    is_yaml = req.command.lstrip().startswith(("apiVersion", "kind:", "---", "#"))
    if len(req.command) > (50_000 if is_yaml else 500):
        raise HTTPException(400, "input too long")
    src = Replay(load(str(ROOT / "fixtures" / "healthy.json.gz"))) if req.mode == "fixture" else Kube(kubeconfig=READER)
    if is_yaml:  # a manifest, as a pull request would ship it
        try:
            res = guard_mod.guard_manifest(src, req.command)
        except Exception as ex:
            raise HTTPException(400, f"could not read the YAML: {ex}")
        remediate.audit("guard", command="(yaml manifest)", verdict=res["verdict"])
        return res
    try:
        argv = shlex.split(req.command)
    except ValueError:
        raise HTTPException(400, "could not read the command")
    res = guard_mod.guard(src, argv)
    remediate.audit("guard", command=req.command, verdict=res["verdict"])
    return res


@app.post("/reset")
def reset():
    _demo_only()
    p = subprocess.run([str(ROOT / "faults" / "reset.sh")], capture_output=True, text=True, timeout=300)
    remediate.audit("reset", rc=p.returncode)
    return {"ok": p.returncode == 0, "output": p.stdout[-300:]}

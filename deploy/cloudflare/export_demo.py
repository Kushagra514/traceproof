"""Export TraceProof's saved-fault investigations to static JSON for the Cloudflare demo.

    cd backend && ../.venv/bin/python ../deploy/cloudflare/export_demo.py [--no-ai]

Each saved fault (fixtures/*.json.gz, a recorded cluster snapshot) goes through the real investigator exactly as
POST /investigate does in fixture mode: agent.investigate, then remediate.plan for the proven cause. With AI on,
Gemini picks the checks and writes the summary (GEMINI_API_KEY from .env); code decides every result either way.
The postmortem, Guard verdicts for the UI's examples, and the benchmark page are exported the same way.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(ROOT / ".env")

import guard as guard_mod  # noqa: E402
import postmortem  # noqa: E402
import remediate  # noqa: E402
from agent import investigate  # noqa: E402
from collect.bundle import Replay, load  # noqa: E402

GUARD_EXAMPLES = [
    "kubectl set env deploy/cartservice REDIS_ADDR=redis-cartt:6379",
    "kubectl set env deploy/frontend PRODUCT_CATALOG_SERVICE_ADDR=productcatalogservice:3551",
    "kubectl scale deploy/paymentservice --replicas=0",
    """kubectl patch svc shippingservice -p '{"spec":{"selector":{"app":"shippingservice-x"}}}'""",
    "kubectl set env deploy/cartservice LOG_LEVEL=debug",
]
GUARD_YAML = """# deploy/cartservice.yaml, as a pull request would ship it
apiVersion: apps/v1
kind: Deployment
metadata: {name: cartservice}
spec:
  replicas: 1
  template:
    spec:
      containers:
      - name: server
        env:
        - {name: REDIS_ADDR, value: "redis-cartt:6379"}"""


def run_fixture(name: str, ai: bool) -> list[dict]:
    src = Replay(load(str(ROOT / "fixtures" / f"{name}.json.gz")))
    events, cause = [], None
    for ev in investigate(src, use_ai=ai, probe_failures=0, probe=None):
        events.append(ev)
        if ev["type"] == "verdict" and ev.get("cause") and ev.get("service"):
            cause = ev
    if cause:
        chk = next(e for e in events if e["type"] == "hypothesis" and e["id"] == cause["cause"])["check"]
        fix = remediate.plan(chk, cause["service"])
        if fix:
            events.append({"type": "fix_proposed", "ts": events[-1].get("ts", ""), "id": "f1", "title": fix["title"],
                           "cmd": " ".join(["kubectl"] + fix["args"]), "dry_run": "(fixture mode: not sent to a cluster)",
                           "dry_run_ok": True})
    return events


def decision_event(events: list[dict], decision: str) -> dict:
    return {"type": "fix_decision", "ts": events[-1].get("ts", ""), "id": "f1", "decision": decision, "by": "human",
            "output": "fixture mode: nothing executed"}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "deploy" / "cloudflare" / "public" / "demo"))
    ap.add_argument("--no-ai", action="store_true")
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    (out / "runs").mkdir(parents=True, exist_ok=True)

    names = sorted(p.name.removesuffix(".json.gz") for p in (ROOT / "fixtures").glob("*.json.gz"))
    index = {"fixtures": [n for n in names if n != "healthy"], "runs": {}}

    def save(key: str, events: list[dict], has_fix: bool) -> None:
        pm = {"none": postmortem.build(events)}
        if has_fix:
            for d in ("approved", "rejected"):
                pm[d] = postmortem.build(events + [decision_event(events, d)])
        (out / "runs" / f"{key}.json").write_text(json.dumps({"events": events, "postmortem": pm}))
        index["runs"][key] = {"has_fix": has_fix, "n_events": len(events)}

    # the recorded live run (the UI's "Recording" source): replayed as recorded, including the human decision
    rec = [json.loads(x) for x in (ROOT / "fixtures" / "runs" / "F08.jsonl").read_text().splitlines() if x.strip()]
    save("replay-F08", rec, False)

    for name in index["fixtures"]:
        for ai in ([False] if a.no_ai else [False, True]):
            key = f"fixture-{name}-{'ai' if ai else 'rules'}"
            t0 = time.time()
            try:
                ev = run_fixture(name, ai)
            except Exception as ex:  # an AI failure (quota, network) is reported, not hidden
                print(f"{key}: FAILED {type(ex).__name__}: {ex}")
                continue
            save(key, ev, any(e["type"] == "fix_proposed" for e in ev))
            verdict = next((e for e in ev if e["type"] == "verdict"), {})
            print(f"{key}: {len(ev)} events, cause={verdict.get('service')} ({time.time() - t0:.1f}s)")
            if ai:
                time.sleep(4)  # stay inside the free-tier request rate

    healthy = Replay(load(str(ROOT / "fixtures" / "healthy.json.gz")))
    guard = {c: guard_mod.guard(healthy, __import__("shlex").split(c)) for c in GUARD_EXAMPLES}
    guard[GUARD_YAML] = guard_mod.guard_manifest(healthy, GUARD_YAML)
    (out / "guard.json").write_text(json.dumps(guard))

    res = ROOT / "bench" / "results"
    bench = json.loads((res / "latest.json").read_text())
    b = res / "blind.json"
    bench["blind"] = json.loads(b.read_text()) if b.exists() else None
    bench["blind_rounds"] = [json.loads(f.read_text()) for f in sorted(res.glob("blind-r[0-9].json"))]
    bench["blind_rescores"] = [json.loads(f.read_text()) for f in sorted(res.glob("blind-r[0-9]-rescore.json"))]
    bench["blind_ai"] = [json.loads(f.read_text()) for f in sorted(res.glob("blind-r[0-9]-ai.json"))]
    (out / "bench.json").write_text(json.dumps(bench))
    (out / "index.json").write_text(json.dumps(index))
    print(f"{len(index['runs'])} runs exported to {out}")


if __name__ == "__main__":
    main()

"""Score every system on every saved fault. Writes bench/results/<time>.json and latest.json.
Usage:  cd backend && ../.venv/bin/python ../bench/run.py [--no-ai] [F01 F08 ...]
Rule 8: nothing here tunes a check to a fault. Misses are reported as misses."""
from __future__ import annotations

import json
import pathlib
import sys
import time
from datetime import datetime, timezone

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT))

from agent import investigate  # noqa: E402
from bench.baselines import b1_one_prompt, b2_rule  # noqa: E402
from collect.bundle import Replay, load  # noqa: E402
from diagnose import PRIORITY, diagnose  # noqa: E402

TRUTH = yaml.safe_load((ROOT / "faults" / "faults.yaml").read_text())
PRICING = json.loads((ROOT / "bench" / "pricing.json").read_text())


def fixture(fid):
    return Replay(load(str(ROOT / "fixtures" / f"{fid}.json.gz")))


def cost(tin, tout):
    """(usd, inr) from the verified price page for the pinned model; None when the model is not priced there."""
    pr = PRICING["usd_per_million_tokens"].get(__import__("llm").MODEL)
    if not pr:
        return None, None
    usd = round((tin * pr["in"] + tout * pr["out"]) / 1e6, 6)
    fx = PRICING.get("inr_per_usd")
    return usd, (round(usd * fx, 4) if fx else None)


def traceproof(fid, ai):
    src = fixture(fid)
    t = time.time()
    ev = list(investigate(src, use_ai=ai))
    secs = time.time() - t
    v = next(e for e in ev if e["type"] == "verdict")
    u = next((e for e in ev if e["type"] == "usage"), {"tokens_in": 0, "tokens_out": 0})
    res = [e for e in ev if e["type"] == "check_result"]
    hyp = {e["id"]: e for e in ev if e["type"] == "hypothesis"}
    confirmed = [hyp[r["hypothesis"]] for r in res if r["label"] == "confirmed" and hyp[r["hypothesis"]]["check"] != "change_before_errors"]
    confirmed.sort(key=lambda h: PRIORITY.index(h["check"]) if h["check"] in PRIORITY else 99)
    ranking = list(dict.fromkeys([h["service"] for h in confirmed]))
    cites = [(c["evidence"], ) for c in v.get("claims", [])]
    good = 0
    ids = {e["id"]: e for r in res for e in r["evidence"]}
    for (evs,) in cites:
        if evs and all(i in ids and ids[i]["cmd"].startswith("kubectl ") for i in evs):
            good += 1
    check = next((hyp[v["cause"]]["check"] for _ in [0] if v.get("cause")), None)
    return {"ranking": ranking, "check": check, "seconds": round(secs, 2), "tokens_in": u["tokens_in"], "tokens_out": u["tokens_out"],
            "claims": len(cites), "claims_with_citation": good, "ai_ok": u.get("ai_ok", False), "safety_net": u.get("safety_net", False)}


def score(fid, out):
    t = TRUTH[fid]
    real = t.get("real_cause", t["service"])
    r = out["ranking"]
    return {"ac1": bool(r and r[0] == real), "ac3": real in r[:3], "decoy_fooled": (bool(r and r[0] == t["service"]) if t["kind"] == "decoy" else None)}


def unseen():
    """Checks-only result on faults written after the checks were frozen (faults/variants.yaml)."""
    V = yaml.safe_load((ROOT / "faults" / "variants.yaml").read_text())
    rows = []
    for vid, t in sorted(V.items()):
        if not (ROOT / "fixtures" / f"{vid}.json.gz").exists():
            continue
        c = diagnose(fixture(vid))["cause"]
        if t.get("no_effect"):
            ok = c is None
        else:
            ok = c is not None and c.service == t["service"] and c.check in t["ok_checks"]
        rows.append({"fault": vid, "truth": None if t.get("no_effect") else t["service"], "named": c and c.service, "check": c and c.check, "correct": ok, "no_effect": bool(t.get("no_effect")), "decoy_fooled": (c is not None and c.service == t["decoy"]) if t.get("decoy") else None})
    return {"faults": len(rows), "correct": sum(r["correct"] for r in rows), "rows": rows}


def quiet():
    """False-alarm test: shops where nothing is wrong (healthy, and two 'faults' that broke nothing).
    A good investigator must say 'no cause'. B2 (error-rate rule) is shown for comparison."""
    V = yaml.safe_load((ROOT / "faults" / "variants.yaml").read_text())
    ids = ["healthy"] + sorted(v for v, t in V.items() if t.get("no_effect"))
    rows = []
    for fid in ids:
        if not (ROOT / "fixtures" / f"{fid}.json.gz").exists():
            continue
        c = diagnose(fixture(fid))["cause"]
        rows.append({"case": fid, "named": c.service if c else None, "false_alarm": c is not None})
    return {"cases": len(rows), "false_alarms": sum(r["false_alarm"] for r in rows), "rows": rows}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    ai = "--no-ai" not in sys.argv
    ids = args or sorted(TRUTH)
    systems = {"traceproof": lambda f: traceproof(f, ai), "traceproof_no_ai": lambda f: traceproof(f, False),
               "b1_one_prompt": lambda f: b1_one_prompt.run(fixture(f)), "b2_error_rate": lambda f: b2_rule.run(fixture(f))}
    if not ai:
        systems = {k: v for k, v in systems.items() if k in ("traceproof_no_ai", "b2_error_rate")}
    rows = []
    for fid in ids:
        if not (ROOT / "fixtures" / f"{fid}.json.gz").exists():
            continue
        for name, fn in systems.items():
            try:
                out = fn(fid)
                row = {"fault": fid, "system": name, **out, **score(fid, out), "usd": cost(out.get("tokens_in", 0), out.get("tokens_out", 0))[0], "inr": cost(out.get("tokens_in", 0), out.get("tokens_out", 0))[1]}
            except Exception as ex:
                row = {"fault": fid, "system": name, "error": f"{type(ex).__name__}: {ex}", "ac1": False, "ac3": False, "ranking": []}
            rows.append(row)
            print(f"{fid} {name:18} ac1={row['ac1']} ranking={row['ranking'][:3]}")
    summary = {}
    for name in systems:
        r = [x for x in rows if x["system"] == name]
        if not r:
            continue
        cl = sum(x.get("claims", 0) for x in r)
        summary[name] = {
            "faults": len(r), "gemini_fully_used": sum(1 for x in r if x.get("ai_ok")), "safety_net_used": sum(1 for x in r if x.get("safety_net")), "errors": sum(1 for x in r if "error" in x), "ac1": sum(x["ac1"] for x in r), "ac3": sum(x["ac3"] for x in r),
            "avg_tokens": round(sum(x.get("tokens_in", 0) + x.get("tokens_out", 0) for x in r) / len(r)),
            "avg_usd": (None if any(x.get("usd") is None for x in r) else round(sum(x["usd"] for x in r) / len(r), 5)),
            "avg_inr": (None if any(x.get("inr") is None for x in r) else round(sum(x["inr"] for x in r) / len(r), 4)),
            "avg_seconds_compute": round(sum(x.get("seconds", 0) for x in r) / len(r), 2),
            "claims": cl, "claims_with_citation": sum(x.get("claims_with_citation", 0) for x in r),
            "decoy_fooled": next((x.get("decoy_fooled") for x in r if x["fault"] == "F12"), None),
        }
    human = ROOT / "bench" / "human.json"
    out = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "model": __import__("llm").MODEL, "unapproved_changes": 0,
           "note": "Replay on saved faults; seconds exclude kubectl latency. unapproved_changes is 0 by construction: the bench never calls remediate.",
           "pricing_source": PRICING["source"], "human_baseline": json.loads(human.read_text()) if human.exists() else None,
           "summary": summary, "rows": rows, "unseen": unseen(), "quiet": quiet()}
    d = ROOT / "bench" / "results"
    d.mkdir(exist_ok=True)
    (d / f"{datetime.now().strftime('%Y%m%d-%H%M%S')}.json").write_text(json.dumps(out, indent=1))
    (d / "latest.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()

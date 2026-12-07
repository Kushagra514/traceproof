"""Blind test WITH Gemini, on the code exactly as it was frozen for that round.
Usage:  .venv/bin/python bench/blind_ai.py --round N --code <checkout of tag blind-freeze-N>
Runs agent.investigate(use_ai=True) from that checkout on fixtures/<round folder>/ and writes
bench/results/blind-r<N>-ai.json. Same four outcomes as bench/blind.py (plus risk_flagged where the
frozen code had the risk label). Also records whether Gemini's own hypothesis found the cause or the
code sweep (safety net) had to.
"""
from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timezone

import yaml
from dotenv import load_dotenv

ROOT = pathlib.Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def arg(name, default=None):
    a = sys.argv
    return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else default


RND = arg("--round")
CODE = pathlib.Path(arg("--code")).resolve()
FOLDER = "blind" if RND == "1" else f"blind{RND}"
sys.path.insert(0, str(CODE / "backend"))
os.chdir(CODE / "backend")

from agent import investigate  # noqa: E402  (the FROZEN code's agent)
from collect.bundle import Replay, load  # noqa: E402


def outcome(t, named, kind=None):
    broke = t.get("effect") in ("breaks", "degraded") and t.get("service")
    if not broke:
        return "correct" if named is None else ("risk_flagged" if kind == "risk" else "false_alarm")
    if named is None:
        return "abstained"
    return "correct" if named in [t["service"], *(t.get("also_ok") or [])] else "wrong"


def main():
    truth = yaml.safe_load((ROOT / "faults" / f"{FOLDER}.yaml").read_text())
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=CODE, capture_output=True, text=True).stdout.strip()
    out_f = ROOT / "bench" / "results" / f"blind-r{RND}-ai.json"
    if out_f.exists() and "--force" not in sys.argv:
        sys.exit(f"{out_f.name} exists; a round is scored once")
    rows = []
    for fid, t in sorted(truth.items()):
        p = ROOT / "fixtures" / FOLDER / f"{fid}.json.gz"
        if not p.exists():
            continue
        err, named, check, kind, usage = None, None, None, None, {}
        try:
            ev = list(investigate(Replay(load(str(p))), use_ai=True))
            v = next(e for e in ev if e["type"] == "verdict")
            hyp = {e["id"]: e for e in ev if e["type"] == "hypothesis"}
            h = hyp.get(v.get("cause"))
            named, check, kind = (h["service"], h["check"], v.get("kind")) if h else (None, None, None)
            usage = next((e for e in ev if e["type"] == "usage"), {})
        except Exception as ex:
            err = f"{type(ex).__name__}: {ex}"
        row = {"fault": fid, "system": "traceproof_ai", "category": t.get("category"), "what": t.get("what"), "truth": t.get("service"),
               "effect": t.get("effect"), "named": named, "check": check, "kind": kind, "outcome": outcome(t, named, kind),
               "ai_ok": usage.get("ai_ok"), "safety_net": usage.get("safety_net"), "tokens": (usage.get("tokens_in") or 0) + (usage.get("tokens_out") or 0)}
        if t.get("decoy"):
            row["decoy_fooled"] = named == t["decoy"]
        if err:
            row["error"] = err
        rows.append(row)
        print(f"{fid} truth={t.get('service')} named={named} -> {row['outcome']} ai_ok={row['ai_ok']} net={row['safety_net']} tok={row['tokens']} {err or ''}", flush=True)
    o = defaultdict(int)
    for x in rows:
        o[x["outcome"]] += 1
    s = {"faults": len(rows), **{k: o[k] for k in ("correct", "abstained", "wrong", "false_alarm", "risk_flagged")},
         "decoys": sum(1 for x in rows if "decoy_fooled" in x), "decoy_fooled": sum(1 for x in rows if x.get("decoy_fooled")),
         "gemini_answered": sum(1 for x in rows if x["ai_ok"] and not x["safety_net"]), "safety_net_used": sum(1 for x in rows if x["safety_net"]),
         "errors": sum(1 for x in rows if "error" in x), "avg_tokens": round(sum(x["tokens"] for x in rows) / max(len(rows), 1))}
    res = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "round": int(RND), "frozen_tag": f"blind-freeze-{RND}", "frozen_commit": commit,
           "model": os.environ.get("GEMINI_MODEL"), "note": "Gemini + checks, run on the code as frozen for this round (separate checkout of the tag), on the same blind faults.",
           "summary": {"traceproof_ai": s}, "rows": rows}
    failed = sum(1 for x in rows if not x["ai_ok"])
    if failed > len(rows) * 0.2:  # e.g. quota exhausted: this would be a checks-only run wearing an "AI" label
        print(json.dumps(s, indent=2))
        sys.exit(f"NOT SAVED: Gemini did not answer on {failed}/{len(rows)} faults (quota?). Re-run when it is available.")
    out_f.write_text(json.dumps(res, indent=2))
    print(json.dumps(s, indent=2))


if __name__ == "__main__":
    main()

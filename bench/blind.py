"""Blind test: faults written by someone who never saw the checks, AFTER the checks were frozen (git tag).
Usage:  cd backend && ../.venv/bin/python ../bench/blind.py [--round 1] [--tag blind-freeze-1] [--ai]
Writes bench/results/blind-r<round>.json and bench/results/blind.json (the latest round).

Each fault ends in one of four outcomes, so "I don't know" is never hidden inside "wrong":
  correct      named the true service (or one the fault author listed as also fair)
  abstained    named nothing ("inconclusive") although something was broken: honest miss
  wrong        named a different service: the bad kind of miss
  false_alarm  named a service as an outage cause when the change broke nothing
  risk_flagged named a service but labelled it a RISK (customer probe fine) when nothing broke: not an alarm.
               (Rule set 2026-12-07, before any snapshot carried probe data; older snapshots can't produce it.)
Rule 8: nothing here (or anywhere) is tuned to these answers. Misses are reported as misses."""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timezone

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT))

from bench.baselines import b2_rule  # noqa: E402
from collect.bundle import Replay, load  # noqa: E402
from diagnose import diagnose  # noqa: E402


def arg(name, default=None):
    a = sys.argv
    return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else default


def folder(rnd):
    return "blind" if str(rnd) == "1" else f"blind{rnd}"


RND = arg("--round", "1")


def src(fid):
    return Replay(load(str(ROOT / "fixtures" / folder(RND) / f"{fid}.json.gz")))


KIND = {}


def checks_only(fid):
    d = diagnose(src(fid))
    c = d["cause"]
    KIND[fid] = d["kind"]
    return (c.service, c.check) if c else (None, None)


def b2(fid):
    r = b2_rule.run(src(fid))["ranking"]
    return (r[0] if r else None), None


def with_ai(fid):
    from agent import investigate
    ev = list(investigate(src(fid), use_ai=True))
    v = next(e for e in ev if e["type"] == "verdict")
    hyp = {e["id"]: e for e in ev if e["type"] == "hypothesis"}
    h = hyp.get(v.get("cause"))
    return (h["service"], h["check"]) if h else (None, None)


def outcome(t, named, kind=None):
    broke = t.get("effect") in ("breaks", "degraded") and t.get("service")
    if not broke:
        return "correct" if named is None else ("risk_flagged" if kind == "risk" else "false_alarm")
    if named is None:
        return "abstained"
    return "correct" if named in [t["service"], *(t.get("also_ok") or [])] else "wrong"


def main():
    rnd = RND
    truth = yaml.safe_load((ROOT / "faults" / f"{folder(rnd)}.yaml").read_text())
    tag = arg("--tag", f"blind-freeze-{rnd}")
    commit = subprocess.run(["git", "rev-parse", "--short", f"{tag}^{{commit}}"], cwd=ROOT, capture_output=True, text=True).stdout.strip() or None
    systems = {"traceproof_checks": checks_only, "b2_error_rate": b2}
    if "--ai" in sys.argv:
        systems = {"traceproof_ai": with_ai, **systems}
    rows = []
    for fid, t in sorted(truth.items()):
        if not (ROOT / "fixtures" / folder(rnd) / f"{fid}.json.gz").exists():
            continue
        for name, fn in systems.items():
            try:
                named, check = fn(fid)
                err = None
            except Exception as ex:
                named, check, err = None, None, f"{type(ex).__name__}: {ex}"
            row = {"fault": fid, "system": name, "category": t.get("category"), "what": t.get("what"), "truth": t.get("service"),
                   "effect": t.get("effect"), "named": named, "check": check,
                   "kind": KIND.get(fid) if name == "traceproof_checks" else None,
                   "outcome": outcome(t, named, KIND.get(fid) if name == "traceproof_checks" else None)}
            if t.get("decoy"):
                row["decoy_fooled"] = named == t["decoy"]
            if err:
                row["error"] = err
            rows.append(row)
            print(f"{fid} {t.get('category', ''):14} {name:18} truth={t.get('service')} named={named} -> {row['outcome']}")
    summary = {}
    for name in systems:
        r = [x for x in rows if x["system"] == name]
        o = defaultdict(int)
        for x in r:
            o[x["outcome"]] += 1
        cats = defaultdict(lambda: {"faults": 0, "correct": 0})
        for x in r:
            cats[x["category"]]["faults"] += 1
            cats[x["category"]]["correct"] += x["outcome"] == "correct"
        summary[name] = {"faults": len(r), **{k: o[k] for k in ("correct", "abstained", "wrong", "false_alarm", "risk_flagged")},
                         "outage_called_risk": sum(1 for x in r if x.get("kind") == "risk" and x["effect"] in ("breaks", "degraded")),
                         "decoys": sum(1 for x in r if "decoy_fooled" in x), "decoy_fooled": sum(1 for x in r if x.get("decoy_fooled")),
                         "by_category": dict(sorted(cats.items()))}
    out = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "round": int(rnd), "frozen_tag": tag, "frozen_commit": commit,
           "note": "Faults written and injected by an independent author who did not read the detection code, after the code was frozen at the tag above. Ground truth (faults/" + folder(rnd) + ".yaml) was written before scoring.",
           "summary": summary, "rows": rows}
    d = ROOT / "bench" / "results"
    first = d / f"blind-r{rnd}.json"
    if first.exists() and "--force" not in sys.argv:
        # A round is scored once, with the frozen code. Later re-runs (after fixes) are NOT blind: keep them apart.
        out["note"] = "RE-SCORE with later code, NOT a blind result. " + out["note"]
        out["frozen_commit"] = None
        (d / f"blind-r{rnd}-rescore.json").write_text(json.dumps(out, indent=2))
        print(f"round {rnd} already scored; wrote blind-r{rnd}-rescore.json (not blind)")
    else:
        for f in (first, d / "blind.json"):
            f.write_text(json.dumps(out, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

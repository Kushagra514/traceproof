"""Guard: judge a kubectl change BEFORE it is applied, with the same read-only evidence as the investigator.
It never applies anything. Verdicts: allow | warn | block.  Usage:
    python -m guard kubectl set env deploy/cartservice REDIS_ADDR=redis-cartt:6379
"""
from __future__ import annotations

import json
import re
import shlex
import sys

from checks.base import ev, get_json
from checks.config import broken_reference
from topology import EDGES


def _result(verdict: str, summary: str, evidence=None, reasons=None) -> dict:
    return {"verdict": verdict, "summary": summary, "reasons": reasons or [summary], "evidence": evidence or []}


def _services(src):
    e, d = get_json(src, "get", "svc", "-o", "json")
    return e, {i["metadata"]["name"]: {p["port"] for p in i["spec"].get("ports", [])} for i in d.get("items", [])}


KINDS = {"deploy", "deployment", "deployments", "svc", "service", "services", "pod", "pods"}


def _target(args):
    """Name of the workload: from 'deploy/NAME' or 'deploy NAME'."""
    for i, a in enumerate(args):
        if a.startswith("-"):
            continue
        if "/" in a and a.split("/", 1)[0] in KINDS:
            return a.split("/", 1)[1]
        if a in KINDS and i + 1 < len(args):
            return args[i + 1]
    return ""


def _is_service_patch(args):
    return any(a.split("/", 1)[0] in ("svc", "service", "services") for a in args[1:])


def _milli_cpu(s: str) -> float:
    return float(s[:-1]) if s.endswith("m") else float(s) * 1000


def _mem_mi(s: str) -> float:
    m = re.match(r"^(\d+(?:\.\d+)?)(Ki|Mi|Gi)?$", s)
    if not m:
        return 0.0
    return float(m.group(1)) * {"Ki": 1 / 1024, "Mi": 1, "Gi": 1024, None: 1 / 1048576}[m.group(2)]


def _usage(src, name):
    top = src.run("top", "pods")
    for line in top.stdout.splitlines():
        m = re.match(rf"^{re.escape(name)}-\S+\s+(\d+m?)\s+(\d+\w+)", line)
        if m:
            return top, m.group(1), m.group(2)
    return top, None, None


def guard(src, argv: list[str]) -> dict:
    a = list(argv)
    if a and a[0] == "kubectl":
        a = a[1:]
    if not a:
        return _result("allow", "Empty command.")
    verb = a[0]
    if verb == "set" and len(a) > 1 and a[1] == "env":
        es, services = _services(src)
        for tok in a[2:]:
            if "=" in tok and not tok.startswith("-") and "/" not in tok.split("=", 1)[0]:
                k, v = tok.split("=", 1)
                bad = broken_reference(v, services)
                if bad:
                    why, token = bad
                    return _result("block", f"{k}={v} would break {_target(a) or 'the workload'}: {why}.", [ev(es, why, v.split(":")[0])])
        return _result("allow", "Environment values look valid (every host:port points at a real Service port).", [ev(es, f"{len(services)} Services checked")])
    if verb == "scale":
        n = next((int(x.split("=", 1)[1]) for x in a if x.startswith("--replicas=")), None)
        name = _target(a)
        if n == 0:
            callers = sorted({s for s, t in EDGES if t == name})
            if callers:
                return _result("block", f"Scaling {name} to 0 switches it off; {', '.join(callers)} call it and will fail.",
                               [{"id": "g1", "cmd": "(static call graph of Online Boutique)", "excerpt": f"{', '.join(callers)} -> {name}", "highlight": name}])
            return _result("warn", f"Scaling {name} to 0 switches it off. Nothing in the call graph depends on it, but check first.")
        return _result("allow", f"Scaling {name} to {n} replicas.")
    if verb == "patch" and _is_service_patch(a):
        name = _target(a)
        raw = next((a[i + 1] for i, x in enumerate(a) if x in ("-p", "--patch") and i + 1 < len(a)), None)
        try:
            sel = json.loads(raw).get("spec", {}).get("selector") if raw else None
        except json.JSONDecodeError:
            sel = None
        if sel:
            ep, d = get_json(src, "get", "pods", "-o", "json")
            matches = [p["metadata"]["name"] for p in d.get("items", []) if all(p["metadata"].get("labels", {}).get(k) == v for k, v in sel.items())]
            if not matches:
                return _result("block", f"Selector {sel} matches no pod, so Service {name} would have no endpoints.", [ev(ep, f"no pod carries labels {sel}", str(list(sel.values())[0]))])
            return _result("allow", f"Selector {sel} matches {len(matches)} pod(s).", [ev(ep, f"{len(matches)} matching pod(s)")])
        return _result("allow", "Patch does not change a selector.")
    if verb == "set" and len(a) > 1 and a[1] == "resources":
        name = _target(a)
        lim = next((x.split("=", 1)[1] for x in a if x.startswith("--limits=")), "")
        limits = dict(p.split("=", 1) for p in lim.split(",") if "=" in p)
        top, cpu, mem = _usage(src, name)
        if "memory" in limits and mem and _mem_mi(limits["memory"]) < _mem_mi(mem):
            return _result("block", f"{name} uses {mem} of memory now; a limit of {limits['memory']} would get it OOMKilled.", [ev(top, f"{name} memory use: {mem}", mem)])
        if "cpu" in limits and cpu and _milli_cpu(limits["cpu"]) < _milli_cpu(cpu):
            return _result("warn", f"{name} uses {cpu} CPU now; a limit of {limits['cpu']} would throttle it.", [ev(top, f"{name} cpu use: {cpu}", cpu)])
        return _result("allow", "New limits are above current usage." if (cpu or mem) else "No usage data; limits not compared.")
    if verb == "set" and len(a) > 1 and a[1] == "image":
        return _result("warn", "Image change: the tag's existence is not checked here (no registry access). Watch the rollout.")
    return _result("allow", f"No rule for 'kubectl {verb}'; nothing found wrong.")


if __name__ == "__main__":
    from collect.kube import Kube
    r = guard(Kube(), sys.argv[1:] if len(sys.argv) > 1 else shlex.split(input("kubectl command: ")))
    print(r["verdict"].upper(), "-", r["summary"])
    for e in r["evidence"]:
        print("  evidence:", e["cmd"], "->", e["excerpt"])
    sys.exit({"allow": 0, "warn": 0, "block": 2}[r["verdict"]])

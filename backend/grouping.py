"""Many error signals -> one cause. Counts every distinct error signal (an error template in a service's logs,
a pod not ready, a service switched off, a failing shop probe) and sorts each into: the root cause, symptoms
(services that call the cause, directly or through others), or unrelated."""
from __future__ import annotations

from topology import EDGES


def upstream_of(service: str) -> set[str]:
    """Every service that depends on `service`, directly or indirectly."""
    out, todo = set(), [service]
    while todo:
        t = todo.pop()
        for s, d in EDGES:
            if d == t and s not in out:
                out.add(s)
                todo.append(s)
    return out


def signals(narrow: dict, probe_failures: int = 0) -> list[dict]:
    sig = []
    for svc, v in narrow["services"].items():
        for tpl, count in v.get("templates", []):
            sig.append({"service": svc, "kind": "log errors", "text": f"{count}x {tpl[:90]}"})
    for u in narrow.get("unready", []):
        sig.append({"service": u["service"], "kind": "pod", "text": f"{u['state']} (restarts {u['restarts']})"})
    for z in narrow.get("scaled_to_zero", []):
        sig.append({"service": z, "kind": "replicas", "text": "scaled to 0"})
    if probe_failures:
        sig.append({"service": "frontend", "kind": "probe", "text": f"shop page failed {probe_failures} probe(s)"})
    return sig


def group(narrow: dict, cause: str | None, probe_failures: int = 0) -> dict:
    sig = signals(narrow, probe_failures)
    up = upstream_of(cause) if cause else set()
    for s in sig:
        s["role"] = "cause" if s["service"] == cause else "symptom" if s["service"] in up else "unrelated"
    services = sorted({s["service"] for s in sig})
    return {"type": "grouping", "signals": len(sig), "services": len(services), "cause": cause,
            "symptom_services": sorted({s["service"] for s in sig if s["role"] == "symptom"}),
            "unrelated_services": sorted({s["service"] for s in sig if s["role"] == "unrelated"}),
            "items": sig[:40]}

"""Shrink a whole cluster into a small brief: who has errors, when it started, what changed."""
from __future__ import annotations

import json

from checks.base import get_json
from checks.timing import change_times
from collect.logs import analyse
from redact import redact


# Observability and traffic tooling are not suspects: an incident in the shop is never 'caused by' them.
TOOLING = {"jaeger", "loadgenerator"}


def narrow(src, since: str = "10m") -> dict:
    _, dep = get_json(src, "get", "deploy", "-o", "json")
    names = sorted(i["metadata"]["name"] for i in dep.get("items", []) if i["metadata"]["name"] not in TOOLING)
    svcs, changes = {}, []
    for n in names:
        lg = src.run("logs", f"deploy/{n}", f"--since={since}", "--tail=300")
        svcs[n] = analyse(lg.stdout) if lg.rc == 0 else {"lines": 0, "errors": 0, "first_error": None, "templates": []}
        _, ch = change_times(src, n)
        for rev, at in ch:
            if rev >= 2:
                changes.append({"service": n, "revision": rev, "at": at})
    _, pods = get_json(src, "get", "pods", "-o", "json")
    unready = []
    for p in pods.get("items", []):
        st = p.get("status", {}).get("containerStatuses", [])
        if p["metadata"].get("deletionTimestamp"):
            continue
        for cs in st:
            w = cs.get("state", {}).get("waiting", {}).get("reason")
            if not cs.get("ready") and (w or cs.get("restartCount", 0)):
                unready.append({"service": p["metadata"].get("labels", {}).get("app"), "state": w or "running-not-ready", "restarts": cs.get("restartCount", 0)})
    zero = [i["metadata"]["name"] for i in dep.get("items", []) if i["spec"].get("replicas") == 0]
    firsts = [v["first_error"] for v in svcs.values() if v["first_error"]]
    return {"services": svcs, "changes": sorted(changes, key=lambda c: c["at"]), "unready": unready,
            "scaled_to_zero": zero, "first_error": min(firsts) if firsts else None}


def brief(n: dict, limit: int = 4000) -> tuple[str, int]:
    """Text for Gemini, redacted, under `limit` bytes. Returns (text, items_redacted)."""
    lines = [f"First error seen: {n['first_error']}", "Services with errors (errors, first error, top log templates):"]
    for s, v in sorted(n["services"].items(), key=lambda kv: -kv[1]["errors"]):
        if v["errors"]:
            t = "; ".join(f"[{c}x] {tpl[:140]}" for tpl, c in v["templates"][:2])
            lines.append(f"- {s}: {v['errors']} errors, first {v['first_error']}. {t}")
    lines.append("Changes (rollouts): " + (", ".join(f"{c['service']} rev{c['revision']} at {c['at']}" for c in n["changes"]) or "none"))
    lines.append("Scaled to zero: " + (", ".join(n["scaled_to_zero"]) or "none"))
    lines.append("Pods not ready: " + (json.dumps(n["unready"]) if n["unready"] else "none"))
    text, k = redact("\n".join(lines))
    return text.encode()[:limit].decode(errors="ignore"), k

from __future__ import annotations

from datetime import datetime

from checks.base import INCONCLUSIVE, RULED_OUT, CheckResult, ev, get_json


def _t(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")


def change_times(src, service: str):
    """[(revision, created_at)] for the service's ReplicaSets (each rollout makes one)."""
    e, d = get_json(src, "get", "rs", "-o", "json")
    out = []
    for r in d.get("items", []):
        if r["metadata"].get("labels", {}).get("app") == service:
            rev = int(r["metadata"].get("annotations", {}).get("deployment.kubernetes.io/revision", 0))
            out.append((rev, r["metadata"]["creationTimestamp"]))
    return e, sorted(out)


def change_before_errors(src, service: str, ctx=None) -> CheckResult:
    """Did this service change BEFORE the first error? A change after the errors started cannot have caused them.
    ctx = {"first_error": "2026-12-06T13:05:47Z"} from narrowing."""
    e, ch = change_times(src, service)
    first = (ctx or {}).get("first_error")
    if len(ch) < 2:
        return CheckResult("change_before_errors", service, RULED_OUT, "No rollout recorded for this service.", [ev(e, "only one ReplicaSet revision")])
    rev, at = ch[-1]
    if not first:
        return CheckResult("change_before_errors", service, INCONCLUSIVE, "First error time unknown.", [ev(e, f"revision {rev} created {at}", at)])
    if _t(at) > _t(first):
        return CheckResult("change_before_errors", service, RULED_OUT,
                           f"{service} changed at {at}, after the first error ({first}). It cannot be the cause.",
                           [ev(e, f"revision {rev} created {at}", at)])
    return CheckResult("change_before_errors", service, INCONCLUSIVE,
                       f"{service} changed at {at}, before the first error ({first}). Timing alone is not proof; another check must confirm.",
                       [ev(e, f"revision {rev} created {at}", at)])

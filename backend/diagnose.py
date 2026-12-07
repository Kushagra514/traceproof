"""Diagnosis WITHOUT any AI: run every check on every service, pick the most specific confirmed one.
Used for tests (P2), as baseline B2.5, and as the fallback if Gemini is down."""
from __future__ import annotations

from checks import CHECKS
from checks.base import CONFIRMED
from impact import kind, user_impact
from narrow import narrow

# More specific explanations first.
PRIORITY = ["replicas_zero", "image_pull", "config_error", "cannot_schedule", "cannot_create", "oom_killed", "env_diff", "no_endpoints", "port_mismatch", "policy_blocks", "rollout_stuck", "crash_loop", "resource_limits"]


def diagnose(src, probe: dict | None = None) -> dict:
    n = narrow(src)
    ctx = {"first_error": n["first_error"]}
    results = []
    for svc in sorted(n["services"]):
        for name, fn in CHECKS.items():
            results.append(fn(src, svc, ctx))
    confirmed = [r for r in results if r.label == CONFIRMED]
    confirmed.sort(key=lambda r: PRIORITY.index(r.check) if r.check in PRIORITY else 99)
    imp = user_impact(src, probe, confirmed[0].service if confirmed else None)
    # kind: "cause" of an outage, or "risk" when the customer probe shows nobody is hurting (see impact.py)
    return {"cause": confirmed[0] if confirmed else None, "kind": kind(imp) if confirmed else None, "impact": imp,
            "confirmed": confirmed, "results": results, "narrow": n}

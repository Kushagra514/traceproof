"""Are customers hurting right now? Splits "cause of this outage" from "latent risk".

A confirmed check proves something is misconfigured; it does not prove users feel it (blind tests B10, R17, T04,
T17: a real mistake while every page still worked). Two signals, either one means an outage:
  1. the named service has NO available pod: whatever calls it is failing, so it is never "just a risk"
  2. the customer journey probe failed (home, product, add to cart, cart, checkout; see probe.journey)
Only when the service still has serving pods AND the journey passed is the finding a RISK.
  hurt       -> CAUSE of an outage
  not_seen   -> RISK (fix it, but nobody is down)
  unknown    -> no probe result (older snapshots): treated as a cause, as before
Blind round 3 showed why both are needed: a probe of / and /cart alone called 8 real outages "risks".
Limits: a page that is only slow, or a broken section the journey doesn't look at, can still be filed as a risk.
"""
from __future__ import annotations

from checks.base import deploy_of


def _no_serving_pods(src, service: str | None):
    if not service:
        return None
    e, d = deploy_of(src, service)
    if d is None:
        return None
    avail = d.get("status", {}).get("availableReplicas") or 0
    if avail == 0:
        return f"{service} has no available pod ({d.get('spec', {}).get('replicas', 0)} wanted), so every call to it fails."
    return None


def user_impact(src, probe: dict | None = None, service: str | None = None) -> dict:
    down = _no_serving_pods(src, service)
    if down:
        return {"state": "hurt", "why": down}
    if probe is None:
        probe = (getattr(src, "bundle", None) or {}).get("meta", {}).get("probe")
    if not probe or "ok" not in probe:
        return {"state": "unknown", "why": "No customer probe result for this moment."}
    page = probe.get("path", "/")
    if probe["ok"]:
        what = "the whole customer journey (home, product, add to cart, cart, checkout)" if probe.get("journey") else "the shop's home and cart pages"
        return {"state": "not_seen", "why": f"The customer probe completed {what} fine, and {service or 'the service'} still has serving pods."}
    return {"state": "hurt", "why": f"The customer probe saw {page} return {probe.get('status') or 'no answer'}."}


def kind(impact: dict) -> str:
    return "risk" if impact["state"] == "not_seen" else "cause"

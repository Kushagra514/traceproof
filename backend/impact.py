"""Are customers hurting right now? Splits "cause of this outage" from "latent risk".

A confirmed check proves something is misconfigured; it does not prove users feel it (blind tests B10, R17: a real
mistake while every page still loaded). The only direct signal is the synthetic customer probe (probe.py), so:
  hurt       the probe saw a customer page fail      -> the finding is the CAUSE of an outage
  not_seen   the probe loaded every customer page    -> the finding is a RISK (fix it, but nobody is down)
  unknown    no probe result (older snapshots)       -> treated as before: a cause
Limit: the probe loads / and /cart only, so a broken page *section* (e.g. recommendations) can be filed as a risk.
"""
from __future__ import annotations


def user_impact(src, probe: dict | None = None) -> dict:
    if probe is None:
        probe = (getattr(src, "bundle", None) or {}).get("meta", {}).get("probe")
    if not probe or "ok" not in probe:
        return {"state": "unknown", "why": "No customer probe result for this moment."}
    page = probe.get("path", "/")
    if probe["ok"]:
        return {"state": "not_seen", "why": f"The customer probe loaded the shop's pages fine (last: {page} {probe.get('status')} in {probe.get('ms')} ms)."}
    return {"state": "hurt", "why": f"The customer probe saw {page} return {probe.get('status') or 'no answer'}."}


def kind(impact: dict) -> str:
    return "risk" if impact["state"] == "not_seen" else "cause"

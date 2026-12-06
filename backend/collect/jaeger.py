"""Jaeger query (v2 API, /api/v3). Needs: kubectl port-forward svc/jaeger 16686:16686"""
from __future__ import annotations

import json
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

BASE = "http://localhost:16686/api/v3"


def _get(path: str, **params) -> dict:
    url = f"{BASE}/{path}" + ("?" + urllib.parse.urlencode(params) if params else "")
    with urllib.request.urlopen(url, timeout=15) as r:
        return json.load(r)


def services() -> list[str]:
    return _get("services").get("services", [])


def error_summary(minutes: int = 10, per_service: int = 50) -> dict:
    """{service: {"traces": n, "error_spans": n, "spans": n}} for the last N minutes."""
    now = datetime.now(timezone.utc)
    t0 = (now - timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")
    t1 = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    out: dict[str, dict] = {}
    for s in services():
        if s == "jaeger":
            continue
        d = _get("traces", **{"query.service_name": s, "query.start_time_min": t0,
                              "query.start_time_max": t1, "query.num_traces": per_service})
        spans = errs = 0
        for rs in d.get("result", {}).get("resourceSpans", []):
            svc = {a["key"]: a["value"].get("stringValue") for a in rs.get("resource", {}).get("attributes", [])}.get("service.name")
            for ss in rs.get("scopeSpans", []):
                for sp in ss.get("spans", []):
                    if svc != s:
                        continue
                    spans += 1
                    if str(sp.get("status", {}).get("code", "")).upper() in ("2", "STATUS_CODE_ERROR"):
                        errs += 1
        out[s] = {"spans": spans, "error_spans": errs}
    return out

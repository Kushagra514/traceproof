from __future__ import annotations

from checks.base import CONFIRMED, INCONCLUSIVE, RULED_OUT, CheckResult, ev, get_json, pods_of


def no_endpoints(src, service: str, ctx=None) -> CheckResult:
    """Pods exist, but the Service points at no pod (its selector matches nothing)."""
    es, sv = get_json(src, "get", "svc", "-o", "json")
    svc = next((i for i in sv.get("items", []) if i["metadata"]["name"] == service), None)
    if svc is None:
        return CheckResult("no_endpoints", service, INCONCLUSIVE, "No Service with this name.", [ev(es, "no such Service")])
    ee, en = get_json(src, "get", "endpoints", "-o", "json")
    ep = next((i for i in en.get("items", []) if i["metadata"]["name"] == service), {})
    addrs = [a for s in ep.get("subsets", []) or [] for a in s.get("addresses", []) or []]
    if addrs:
        return CheckResult("no_endpoints", service, RULED_OUT, f"The Service has {len(addrs)} endpoint(s).", [ev(ee, f"{service}: {len(addrs)} endpoint address(es)")])
    pp, pods = pods_of(src, service)
    running = [p for p in pods if p.get("status", {}).get("phase") == "Running"]
    if not running:
        return CheckResult("no_endpoints", service, INCONCLUSIVE, "No endpoints, but also no running pods (look at the pods instead).", [ev(ee, f"{service}: no endpoints"), ev(pp, "no running pods")])
    sel = svc["spec"].get("selector")
    labels = running[0]["metadata"].get("labels", {})
    return CheckResult("no_endpoints", service, CONFIRMED,
                       f"The {service} Service selects {sel}, but its running pods are labelled app={labels.get('app')}: nothing matches, so it has no endpoints.",
                       [ev(es, f"selector: {sel}", str(sel.get('app')) if sel else ""), ev(pp, f"pod labels: app={labels.get('app')}"), ev(ee, f"{service}: no endpoint addresses", "no endpoint")])

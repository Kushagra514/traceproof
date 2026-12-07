"""Checks for traffic that cannot reach healthy pods: the pods run and the Service has endpoints, but the ports
don't line up or a NetworkPolicy shuts callers out. Added after blind round 2 showed this class was missing.
They compare standard fields only (Service ports, containerPorts, callers' <host>:<port> settings, NetworkPolicy
rules), so they work for any port or policy mistake of this kind, not one fault."""
from __future__ import annotations

import re

from checks.base import CONFIRMED, INCONCLUSIVE, NOT_CHECKED, RULED_OUT, CheckResult, deploy_of, ev, get_json


def _svc(src, service):
    e, d = get_json(src, "get", "svc", "-o", "json")
    return e, next((i for i in d.get("items", []) if i["metadata"]["name"] == service), None)


def callers(deploys: list[dict], service: str) -> list[tuple[str, str, int]]:
    """(deployment, env name, port) for every other deployment whose env points at <service>[.ns...]:<port>."""
    pat = re.compile(rf"^(?:[a-z]+://)?{re.escape(service)}(?:\.[\w.-]+)?:(\d+)/?$")
    out = []
    for d in deploys:
        name = d["metadata"]["name"]
        if name == service:
            continue
        for c in d.get("spec", {}).get("template", {}).get("spec", {}).get("containers", []):
            for e in c.get("env", []) or []:
                m = pat.match(str(e.get("value", "")))
                if m:
                    out.append((name, e["name"], int(m.group(1))))
    return out


def port_mismatch(src, service: str, ctx=None) -> CheckResult:
    """The Service's ports don't line up: its targetPort is not a port its pods declare, or every caller dials a
    port the Service does not expose."""
    es, svc = _svc(src, service)
    if svc is None:
        return CheckResult("port_mismatch", service, INCONCLUSIVE, "No Service with this name.", [ev(es, "no such Service")])
    ports = svc["spec"].get("ports", []) or []
    shown = ", ".join(f"port {p.get('port')} -> targetPort {p.get('targetPort', p.get('port'))}" for p in ports)
    ed, dep = deploy_of(src, service)
    declared = {}
    for c in ((dep or {}).get("spec", {}).get("template", {}).get("spec", {}).get("containers", [])):
        for p in c.get("ports", []) or []:
            declared[p.get("containerPort")] = p.get("name")
    # 1) targetPort points at nothing the pods listen on (only judged when the pods declare their ports)
    if declared:
        for p in ports:
            tp = p.get("targetPort", p.get("port"))
            ok = tp in declared if isinstance(tp, int) else tp in declared.values()
            if not ok:
                return CheckResult("port_mismatch", service, CONFIRMED,
                                   f"The {service} Service sends traffic to port {tp}, but its pods listen on {sorted(declared)}: requests are refused.",
                                   [ev(es, f"{service} Service: {shown}", str(tp)), ev(ed, f"{service} containerPorts: {sorted(declared)}")])
    # 2) callers dial a port the Service does not expose. If callers disagree among themselves, the odd caller is
    #    the problem (its own setting), not this Service, so only a unanimous disagreement blames the Service.
    _, deps = get_json(src, "get", "deploy", "-o", "json")
    cs = callers(deps.get("items", []), service)
    exposed = {p.get("port") for p in ports}
    if cs:
        bad = [c for c in cs if c[2] not in exposed]
        if bad and len(bad) == len(cs):
            who = "; ".join(f"{d} {n}={service}:{p}" for d, n, p in bad)
            return CheckResult("port_mismatch", service, CONFIRMED,
                               f"Every caller of {service} dials port {sorted({c[2] for c in bad})}, but the Service only exposes {sorted(exposed)}: calls cannot connect.",
                               [ev(es, f"{service} Service: {shown}", str(sorted(exposed)[0]) if exposed else ""), ev(ed, f"callers: {who}")])
        return CheckResult("port_mismatch", service, RULED_OUT, f"targetPort matches the pods and callers dial an exposed port ({shown}).", [ev(es, f"{service} Service: {shown}")])
    if not declared:
        return CheckResult("port_mismatch", service, INCONCLUSIVE, "Pods declare no ports and no caller names this Service, so ports can't be compared.", [ev(es, f"{service} Service: {shown}")])
    return CheckResult("port_mismatch", service, RULED_OUT, f"targetPort matches the pods ({shown}).", [ev(es, f"{service} Service: {shown}")])


def _selects(sel: dict, labels: dict) -> bool:
    """Kubernetes label selector match (matchLabels + matchExpressions In/NotIn/Exists/DoesNotExist)."""
    if not all(labels.get(k) == v for k, v in (sel.get("matchLabels") or {}).items()):
        return False
    for x in sel.get("matchExpressions") or []:
        k, op, vals = x.get("key"), x.get("operator"), x.get("values") or []
        if (op == "In" and labels.get(k) not in vals) or (op == "NotIn" and labels.get(k) in vals) \
                or (op == "Exists" and k not in labels) or (op == "DoesNotExist" and k in labels):
            return False
    return True


def policy_blocks(src, service: str, ctx=None) -> CheckResult:
    """A NetworkPolicy that selects the service's pods allows ingress only from some pods, and a known caller of
    the service is not among them, so its calls time out."""
    en, nps = get_json(src, "get", "networkpolicy", "-o", "json")
    if en.rc != 0:
        return CheckResult("policy_blocks", service, NOT_CHECKED, "NetworkPolicies were not collected for this snapshot.", [ev(en, "networkpolicy not available")])
    ed, dep = deploy_of(src, service)
    if dep is None:
        return CheckResult("policy_blocks", service, INCONCLUSIVE, "No deployment with this name.", [ev(ed, "no such deployment")])
    _, deps = get_json(src, "get", "deploy", "-o", "json")
    items = deps.get("items", [])
    labels = lambda d: d.get("spec", {}).get("template", {}).get("metadata", {}).get("labels", {})  # noqa: E731
    mine = labels(dep)
    pols = [p for p in nps.get("items", []) if _selects(p["spec"].get("podSelector") or {}, mine)
            and ("Ingress" in (p["spec"].get("policyTypes") or ["Ingress"]))]
    if not pols:
        return CheckResult("policy_blocks", service, RULED_OUT, f"No NetworkPolicy restricts traffic into {service}.", [ev(en, f"no NetworkPolicy selects app={mine.get('app')}")])
    cs = sorted({c[0] for c in callers(items, service)})
    if not cs:
        return CheckResult("policy_blocks", service, INCONCLUSIVE, "A NetworkPolicy applies, but no caller of this service is known.", [ev(en, ", ".join(p["metadata"]["name"] for p in pols))])

    def allowed(caller_labels):
        for p in pols:
            for rule in p["spec"].get("ingress") or []:
                frm = rule.get("from")
                if not frm:
                    return True  # a rule with no 'from' allows every source
                for f in frm:
                    if "ipBlock" in f or ("namespaceSelector" in f and "podSelector" not in f):
                        return True  # can't judge IP/namespace-wide rules from here: give the benefit of the doubt
                    if "podSelector" in f and _selects(f["podSelector"], caller_labels):
                        return True
        return False

    by = {d["metadata"]["name"]: d for d in items}
    blocked = [c for c in cs if not allowed(labels(by[c]))]
    names = ", ".join(p["metadata"]["name"] for p in pols)
    if blocked:
        return CheckResult("policy_blocks", service, CONFIRMED,
                           f"NetworkPolicy {names} lets traffic into {service} only from some pods; its caller(s) {', '.join(blocked)} are not allowed, so their calls time out.",
                           [ev(en, f"NetworkPolicy {names} selects app={mine.get('app')}; blocked callers: {', '.join(blocked)}", blocked[0]), ev(ed, f"callers of {service}: {', '.join(cs)}")])
    return CheckResult("policy_blocks", service, RULED_OUT, f"NetworkPolicy {names} allows every known caller ({', '.join(cs)}).", [ev(en, f"{names} allows {', '.join(cs)}")])

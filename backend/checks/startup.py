"""Checks for pods that never get to run. Added after blind round 1 showed this whole class was missing.
They read only standard Kubernetes status fields (pod conditions, container waiting reasons, ReplicaSet conditions),
so they work for any cause of the same kind, not one fault."""
from __future__ import annotations

from checks.base import CONFIRMED, INCONCLUSIVE, RULED_OUT, CheckResult, container_statuses, deploy_of, ev, get_json, pods_of

CONFIG_REASONS = ("CreateContainerConfigError", "CreateContainerError", "RunContainerError", "InvalidImageName")


def _warnings(src):
    return get_json(src, "get", "events", "--field-selector=type=Warning", "-o", "json")


def _event_for(events, kind, name_pred, reason=None):
    for i in reversed(events.get("items", [])):
        o = i.get("involvedObject", {})
        if o.get("kind") == kind and name_pred(o.get("name", "")) and (reason is None or i.get("reason") == reason):
            return i
    return None


def cannot_schedule(src, service: str, ctx=None) -> CheckResult:
    """A pod of the service is Pending because no node can take it (too-large requests, a nodeSelector/affinity
    no node matches, taints)."""
    ep, pods = pods_of(src, service)
    if not pods:
        return CheckResult("cannot_schedule", service, INCONCLUSIVE, "No pods found.", [ev(ep, "no pods with app=" + service)])
    for p in pods:
        if p["metadata"].get("deletionTimestamp") or p.get("status", {}).get("phase") != "Pending":
            continue
        cond = next((c for c in p["status"].get("conditions", []) if c.get("type") == "PodScheduled" and c.get("status") == "False"), None)
        if not cond:
            continue
        name = p["metadata"]["name"]
        msg = cond.get("message", "") or cond.get("reason", "Unschedulable")
        evid = [ev(ep, f"{name}: Pending, PodScheduled=False: {msg}", "Pending")]
        ee, events = _warnings(src)
        e = _event_for(events, "Pod", lambda n: n == name, "FailedScheduling")
        if e:
            evid.append(ev(ee, e.get("message", ""), "FailedScheduling" if "FailedScheduling" in e.get("message", "") else ""))
        ed, d = deploy_of(src, service)
        spec = (d or {}).get("spec", {}).get("template", {}).get("spec", {})
        why = []
        req = (spec.get("containers") or [{}])[0].get("resources", {}).get("requests")
        if req:
            why.append(f"requests {req}")
        if spec.get("nodeSelector"):
            why.append(f"nodeSelector {spec['nodeSelector']}")
        if spec.get("affinity"):
            why.append("affinity rules set")
        if why:
            evid.append(ev(ed, f"{service} pod template: " + "; ".join(why)))
        return CheckResult("cannot_schedule", service, CONFIRMED, f"A {service} pod cannot be placed on any node: {msg[:160]}", evid)
    return CheckResult("cannot_schedule", service, RULED_OUT, "No pod is stuck unscheduled.", [ev(ep, "no Pending pod with PodScheduled=False")])


def cannot_create(src, service: str, ctx=None) -> CheckResult:
    """The service's ReplicaSet wants pods but Kubernetes refuses to create them (ResourceQuota full,
    LimitRange violated, admission denied). Seen as ReplicaFailure on the ReplicaSet while it is short of pods."""
    er, rs = get_json(src, "get", "rs", "-o", "json")
    mine = [r for r in rs.get("items", []) if any(o.get("kind") == "Deployment" and o.get("name") == service for o in r["metadata"].get("ownerReferences", []))]
    if not mine:
        return CheckResult("cannot_create", service, INCONCLUSIVE, "No ReplicaSet found.", [ev(er, "no ReplicaSet owned by deployment " + service)])
    for r in mine:
        want, have = r.get("spec", {}).get("replicas", 0), r.get("status", {}).get("replicas", 0)
        fail = next((c for c in r.get("status", {}).get("conditions", []) if c.get("type") == "ReplicaFailure" and c.get("status") == "True"), None)
        if want > have and fail:
            name = r["metadata"]["name"]
            msg = fail.get("message", "")
            evid = [ev(er, f"{name}: wants {want} pods, has {have}; ReplicaFailure {fail.get('reason')}: {msg}", fail.get("reason", ""))]
            ee, events = _warnings(src)
            e = _event_for(events, "ReplicaSet", lambda n: n == name, "FailedCreate")
            if e:
                evid.append(ev(ee, e.get("message", ""), "forbidden" if "forbidden" in e.get("message", "") else ""))
            return CheckResult("cannot_create", service, CONFIRMED, f"Kubernetes refuses to create {service} pods: {msg[:160]}", evid)
    return CheckResult("cannot_create", service, RULED_OUT, "Its ReplicaSets have every pod they want, or no creation failure.", [ev(er, "no ReplicaSet short of pods with ReplicaFailure")])


def config_error(src, service: str, ctx=None) -> CheckResult:
    """A container cannot be created or started from its configuration (missing Secret/ConfigMap/key,
    bad image name, bad command)."""
    ep, pods = pods_of(src, service)
    if not pods:
        return CheckResult("config_error", service, INCONCLUSIVE, "No pods found.", [ev(ep, "no pods with app=" + service)])
    for p in pods:
        if p["metadata"].get("deletionTimestamp"):
            continue
        for cs in container_statuses(p):
            w = cs.get("state", {}).get("waiting", {})
            if w.get("reason") in CONFIG_REASONS:
                name = p["metadata"]["name"]
                evid = [ev(ep, f"{name}: {w['reason']}: {w.get('message', '')}", w["reason"])]
                ee, events = _warnings(src)
                e = _event_for(events, "Pod", lambda n: n == name)
                if e:
                    evid.append(ev(ee, e.get("message", ""), "not found" if "not found" in e.get("message", "") else ""))
                return CheckResult("config_error", service, CONFIRMED, f"A {service} container cannot start from its configuration: {(w.get('message') or w['reason'])[:160]}", evid)
    return CheckResult("config_error", service, RULED_OUT, "No container is stuck on a configuration error.", [ev(ep, "no CreateContainerConfigError / CreateContainerError / RunContainerError")])

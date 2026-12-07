"""The three 'pod never gets to run' checks, on small hand-made cluster states (no cluster needed)."""
import json

from checks import CHECKS
from collect.bundle import Replay


def src(pods=None, rs=None, events=None, deploy=None):
    out = lambda o: {"stdout": json.dumps(o), "stderr": "", "rc": 0, "ts": ""}  # noqa: E731
    cmds = {"kubectl get pods -o json": out({"items": pods or []}),
            "kubectl get rs -o json": out({"items": rs or []}),
            "kubectl get events --field-selector=type=Warning -o json": out({"items": events or []}),
            "kubectl get deploy -o json": out({"items": deploy or []})}
    return Replay({"meta": {"taken_at": "2026-12-07T10:00:00Z"}, "cmds": cmds})


def pod(phase="Running", conditions=(), waiting=None, name="svc-1"):
    st = {"name": "server", "ready": phase == "Running" and not waiting, "restartCount": 0, "state": {"waiting": waiting} if waiting else {"running": {}}}
    return {"metadata": {"name": name, "labels": {"app": "svc"}}, "spec": {"containers": [{}]},
            "status": {"phase": phase, "conditions": list(conditions), "containerStatuses": [] if phase == "Pending" and not waiting else [st]}}


def test_unschedulable_pod_is_confirmed_with_reason():
    p = pod("Pending", [{"type": "PodScheduled", "status": "False", "reason": "Unschedulable", "message": "0/1 nodes are available: 1 Insufficient memory."}])
    r = CHECKS["cannot_schedule"](src([p], events=[{"involvedObject": {"kind": "Pod", "name": "svc-1"}, "reason": "FailedScheduling", "message": "0/1 nodes are available: 1 Insufficient memory."}]), "svc")
    assert r.label == "confirmed" and "Insufficient memory" in r.summary and len(r.evidence) == 2


def test_running_pod_is_not_unschedulable():
    assert CHECKS["cannot_schedule"](src([pod()]), "svc").label == "ruled_out"


def test_pending_but_scheduled_pod_is_not_blamed():
    # Pending while the image downloads: it was scheduled, so not this check's business
    p = pod("Pending", [{"type": "PodScheduled", "status": "True"}])
    assert CHECKS["cannot_schedule"](src([p]), "svc").label == "ruled_out"


def rs(want, have, failure=True):
    cond = [{"type": "ReplicaFailure", "status": "True", "reason": "FailedCreate", "message": 'pods "svc-x" is forbidden: exceeded quota'}] if failure else []
    return {"metadata": {"name": "svc-abc", "ownerReferences": [{"kind": "Deployment", "name": "svc"}]},
            "spec": {"replicas": want}, "status": {"replicas": have, "conditions": cond}}


def test_quota_refusal_is_confirmed():
    r = CHECKS["cannot_create"](src(rs=[rs(1, 0)]), "svc")
    assert r.label == "confirmed" and "exceeded quota" in r.summary


def test_old_failure_condition_with_all_pods_present_is_ruled_out():
    assert CHECKS["cannot_create"](src(rs=[rs(1, 1)]), "svc").label == "ruled_out"


def test_other_services_replicasets_are_ignored():
    other = rs(1, 0)
    other["metadata"]["ownerReferences"][0]["name"] = "other"
    assert CHECKS["cannot_create"](src(rs=[other]), "svc").label == "inconclusive"


def test_missing_secret_is_confirmed():
    p = pod("Pending", waiting={"reason": "CreateContainerConfigError", "message": 'secret "db-pass" not found'})
    r = CHECKS["config_error"](src([p]), "svc")
    assert r.label == "confirmed" and "db-pass" in r.summary


def test_crashloop_is_not_a_config_error():
    p = pod(waiting={"reason": "CrashLoopBackOff", "message": "back-off"})
    assert CHECKS["config_error"](src([p]), "svc").label == "ruled_out"

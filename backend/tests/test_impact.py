"""Outage cause vs latent risk: decided by what the customer probe saw, never by the check itself."""
import json

from collect.bundle import Replay
from diagnose import diagnose
from impact import kind, user_impact


def shop(probe=None, available=1):
    # one service whose Service points at the wrong port: a real misconfiguration
    out = lambda o: {"stdout": json.dumps(o), "stderr": "", "rc": 0, "ts": ""}  # noqa: E731
    dep = {"metadata": {"name": "api"}, "status": {"availableReplicas": available}, "spec": {"replicas": 1, "template": {"metadata": {"labels": {"app": "api"}}, "spec": {"containers": [{"name": "server", "ports": [{"containerPort": 80}]}]}}}}
    svc = {"metadata": {"name": "api"}, "spec": {"selector": {"app": "api"}, "ports": [{"port": 80, "targetPort": 81}]}}
    if available is None:
        del dep["status"]
    meta = {"taken_at": "2026-12-07T10:00:00Z", **({"probe": probe} if probe else {})}
    return Replay({"meta": meta, "cmds": {"kubectl get deploy -o json": out({"items": [dep]}), "kubectl get svc -o json": out({"items": [svc]}),
                                          "kubectl logs deploy/api --since=10m --tail=300": {"stdout": "", "stderr": "", "rc": 0, "ts": ""}}})


def test_no_probe_means_unknown_and_stays_a_cause():
    d = diagnose(shop())
    assert d["cause"].check == "port_mismatch" and d["impact"]["state"] == "unknown" and d["kind"] == "cause"


def test_probe_ok_turns_the_finding_into_a_risk_but_still_names_it():
    d = diagnose(shop({"ok": True, "status": 200, "path": "/cart", "ms": 40}))
    assert d["cause"].service == "api" and d["kind"] == "risk"


def test_probe_failing_makes_it_an_outage_cause():
    d = diagnose(shop({"ok": False, "status": 500, "path": "/", "ms": 40}))
    assert d["kind"] == "cause" and "500" in d["impact"]["why"]


def test_live_probe_argument_beats_snapshot():
    assert user_impact(shop({"ok": True}), {"ok": False, "status": 0, "path": "/"})["state"] == "hurt"


def test_probe_error_without_ok_field_is_unknown():
    assert kind(user_impact(shop({"error": "connection refused"}))) == "cause"


def test_service_with_no_serving_pods_is_an_outage_even_if_probe_passes():
    # blind round 3: checkout broke (payment pod gone) while / and /cart still loaded
    d = diagnose(shop({"ok": True, "status": 200, "path": "/cart"}, available=0))
    assert d["kind"] == "cause" and "no available pod" in d["impact"]["why"]


def test_missing_available_count_means_no_serving_pods():
    assert diagnose(shop({"ok": True}, available=None))["kind"] == "cause"


def test_journey_probe_ok_with_serving_pods_is_a_risk():
    d = diagnose(shop({"ok": True, "status": 200, "path": "/cart/checkout", "journey": True}))
    assert d["kind"] == "risk" and "checkout" in d["impact"]["why"]


def test_unreadable_cluster_stops_instead_of_ruling_things_out():
    from agent import investigate

    class Dead:
        def run(self, *a):
            from collect.kube import Evidence
            return Evidence("e1", "kubectl get pods -o json", "", "error: You must be logged in to the server (Unauthorized)", 1, "")
    ev = list(investigate(Dead(), use_ai=False))
    assert ev[-1]["type"] == "verdict" and ev[-1]["cause"] is None and "Unauthorized" in ev[-1]["summary"]

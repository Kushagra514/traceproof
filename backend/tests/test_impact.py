"""Outage cause vs latent risk: decided by what the customer probe saw, never by the check itself."""
import json

from collect.bundle import Replay
from diagnose import diagnose
from impact import kind, user_impact


def shop(probe=None):
    # one service whose Service points at the wrong port: a real misconfiguration
    out = lambda o: {"stdout": json.dumps(o), "stderr": "", "rc": 0, "ts": ""}  # noqa: E731
    dep = {"metadata": {"name": "api"}, "spec": {"replicas": 1, "template": {"metadata": {"labels": {"app": "api"}}, "spec": {"containers": [{"name": "server", "ports": [{"containerPort": 80}]}]}}}}
    svc = {"metadata": {"name": "api"}, "spec": {"selector": {"app": "api"}, "ports": [{"port": 80, "targetPort": 81}]}}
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

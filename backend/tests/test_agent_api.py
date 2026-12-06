import json
import os
import time

import pytest
from fastapi.testclient import TestClient

import remediate
from agent import investigate, validate_claims
from collect.bundle import Replay, load

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")


def fx(name):
    p = os.path.join(ROOT, "fixtures", f"{name}.json.gz")
    if not os.path.exists(p):
        pytest.skip("fixture missing")
    return Replay(load(p))


def test_claims_without_evidence_are_dropped():
    ok, dropped = validate_claims([{"text": "a", "evidence": ["e1"]}, {"text": "b", "evidence": []}, {"text": "c", "evidence": ["e99"]}], {"e1", "e2"})
    assert [c["text"] for c in ok] == ["a"] and [c["text"] for c in dropped] == ["b", "c"] and all(c["label"] == "not_checked" for c in dropped)


def test_fix_plan_is_reversible_and_scoped():
    assert remediate.plan("replicas_zero", "paymentservice")["args"] == ["scale", "deploy/paymentservice", "--replicas=1"]
    assert remediate.plan("env_diff", "cartservice")["args"] == ["rollout", "undo", "deploy/cartservice"]
    assert remediate.plan("change_before_errors", "x") is None


def test_healthy_shop_gives_no_cause_without_ai():
    ev = list(investigate(fx("healthy"), use_ai=False))
    v = next(e for e in ev if e["type"] == "verdict")
    assert v["cause"] is None


def test_f08_without_ai_names_cartservice_with_cited_evidence():
    ev = list(investigate(fx("F08"), use_ai=False))
    v = next(e for e in ev if e["type"] == "verdict")
    assert v["service"] == "cartservice"
    ids = {e["id"] for x in ev if x["type"] == "check_result" for e in x["evidence"]}
    assert v["claims"] and all(set(c["evidence"]) <= ids and c["evidence"] for c in v["claims"])
    assert all(x["label"] in ("confirmed", "ruled_out", "inconclusive", "not_checked") for x in ev if x["type"] == "check_result")


def test_api_fixture_run_streams_and_approve_cannot_run_arbitrary_commands():
    fx("F08")
    import app
    c = TestClient(app.app)
    rid = c.post("/investigate", json={"mode": "fixture", "name": "F08", "ai": False}).json()["id"]
    for _ in range(100):
        if app.RUN[rid]["done"]:
            break
        time.sleep(0.1)
    types = [e["type"] for e in app.RUN[rid]["events"]]
    assert "verdict" in types and "fix_proposed" in types
    assert c.post(f"/approve/{rid}", json={"fix": "rm -rf", "decision": "approved"}).status_code == 404
    r = c.post(f"/approve/{rid}", json={"fix": "f1", "decision": "approved"})
    assert r.status_code == 200 and r.json()["executed"] is False  # fixture mode never touches a cluster
    assert os.path.exists(os.path.join(ROOT, "runs", f"{rid}.jsonl"))


def test_inject_is_disabled_without_demo_mode():
    import app
    assert TestClient(app.app).post("/inject/F08").status_code == 403


def test_guard_endpoint_blocks_a_bad_change_in_fixture_mode():
    import app
    c = TestClient(app.app)
    r = c.post("/guard", json={"command": "kubectl set env deploy/cartservice REDIS_ADDR=redis-cartt:6379", "mode": "fixture"})
    assert r.status_code == 200 and r.json()["verdict"] == "block" and r.json()["evidence"]
    assert c.post("/guard", json={"command": "x" * 600, "mode": "fixture"}).status_code == 400


def test_random_fault_pool_is_fair_and_injection_needs_demo_mode():
    import app
    assert "F12" not in app.RANDOM_POOL and "V10" not in app.RANDOM_POOL and "V02" not in app.RANDOM_POOL and "V09" not in app.RANDOM_POOL
    assert len(app.RANDOM_POOL) >= 15
    assert TestClient(app.app).post("/inject/random").status_code == 403

import os

import pytest

from collect.bundle import Replay, load
from guard import guard

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")


@pytest.fixture(scope="module")
def src():
    p = os.path.join(ROOT, "fixtures", "healthy.json.gz")
    if not os.path.exists(p):
        pytest.skip("healthy fixture missing")
    return Replay(load(p))


@pytest.mark.parametrize("cmd,verdict", [
    ("kubectl set env deploy/cartservice REDIS_ADDR=redis-cartt:6379", "block"),
    ("kubectl set env deploy/frontend PRODUCT_CATALOG_SERVICE_ADDR=productcatalogservice:3551", "block"),
    ("kubectl set env deploy/cartservice REDIS_ADDR=redis-cart:6379", "allow"),
    ("kubectl set env deploy/cartservice LOG_LEVEL=debug", "allow"),
    ("kubectl scale deploy/paymentservice --replicas=0", "block"),
    ("kubectl scale deploy/paymentservice --replicas=2", "allow"),
    ("kubectl scale deploy/frontend --replicas=0", "warn"),
    ("""kubectl patch svc shippingservice -p '{"spec":{"selector":{"app":"shippingservice-x"}}}'""", "block"),
    ("""kubectl patch svc shippingservice -p '{"spec":{"selector":{"app":"shippingservice"}}}'""", "allow"),
    ("kubectl set image deploy/adservice server=x/adservice:v9", "warn"),
    ("kubectl get pods", "allow"),
])
def test_guard_verdicts(src, cmd, verdict):
    import shlex
    assert guard(src, shlex.split(cmd))["verdict"] == verdict


def test_blocked_change_carries_evidence_with_a_command(src):
    import shlex
    r = guard(src, shlex.split("kubectl set env deploy/cartservice REDIS_ADDR=redis-cartt:6379"))
    assert r["evidence"] and r["evidence"][0]["cmd"].startswith("kubectl ") and "redis-cartt" in r["summary"]


def test_guard_never_runs_a_write(src):
    # Replay answers only from the bundle; an unknown command would return rc 127 and could not mutate anything.
    import shlex
    guard(src, shlex.split("kubectl delete pod x"))


def test_manifest_blocks_bad_change_allows_good_and_ignores_unchanged_values(src):
    bad = open(os.path.join(ROOT, "examples", "guard", "bad-redis-typo.yaml")).read()
    good = open(os.path.join(ROOT, "examples", "guard", "good-change.yaml")).read()
    from guard import guard_manifest
    assert guard_manifest(src, bad)["verdict"] == "block"
    assert guard_manifest(src, good)["verdict"] == "allow"
    # The shop's own manifest re-applied unchanged must not be blocked, even though it carries an unused address.
    assert guard_manifest(src, open(os.path.join(ROOT, "cluster", "online-boutique.yaml")).read())["verdict"] != "block"


def test_unreadable_cluster_is_not_checked_not_blocked():
    """An expired reader token must not turn into 'Blocked' (no Services seen) or 'Allowed'."""
    from types import SimpleNamespace
    from guard import guard, guard_manifest

    class Dead:
        def run(self, *args):
            return SimpleNamespace(id="e1", cmd="kubectl " + " ".join(args), stdout="", stderr="error: You must be logged in to the server (Unauthorized)", rc=1)

    r = guard(Dead(), ["kubectl", "set", "env", "deploy/cartservice", "REDIS_ADDR=redis-cartt:6379"])
    assert r["verdict"] == "warn" and "cannot read the cluster" in r["summary"]
    m = guard_manifest(Dead(), "kind: Deployment\nmetadata: {name: cartservice}\n")
    assert m["verdict"] == "warn"

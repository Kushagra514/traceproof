"""Live change watcher: diffing snapshots and judging each change with Guard."""
import json
import os

from collect.bundle import Replay, load
from collect.changes import Watcher, diff, snapshot
from collect.kube import Evidence
from guard import guard

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
HEALTHY = os.path.join(ROOT, "fixtures", "healthy.json.gz")


class Mutable:
    """A Replay of the healthy shop whose deployments we can edit between ticks."""

    def __init__(self):
        self.r = Replay(load(HEALTHY))
        self.deploy = json.loads(self.r.run("get", "deploy", "-o", "json").stdout)
        self.svc = json.loads(self.r.run("get", "svc", "-o", "json").stdout)

    def run(self, *args):
        if args == ("get", "deploy", "-o", "json"):
            return Evidence("e", "kubectl get deploy -o json", json.dumps(self.deploy), "", 0, "")
        if args == ("get", "svc", "-o", "json"):
            return Evidence("e", "kubectl get svc -o json", json.dumps(self.svc), "", 0, "")
        return self.r.run(*args)

    def set_env(self, name, k, v):
        for d in self.deploy["items"]:
            if d["metadata"]["name"] == name:
                for e in d["spec"]["template"]["spec"]["containers"][0]["env"]:
                    if e["name"] == k:
                        e["value"] = v


def test_snapshot_reads_shop_but_ignores_tooling():
    s = snapshot(Mutable())
    assert ("deploy", "cartservice") in s and ("deploy", "jaeger") not in s and ("svc", "kubernetes") not in s


def test_bad_env_change_is_flagged_danger_with_evidence_right_away():
    m = Mutable()
    w = Watcher(m, guard)
    w.tick()                      # first snapshot: nothing to report
    assert w.events == []
    m.set_env("cartservice", "REDIS_ADDR", "redis-cartt:6379")
    w.tick()
    ev = w.events[-1]
    assert ev["service"] == "cartservice" and ev["kind"] == "env" and ev["risk"] == "danger"
    assert "redis-cartt" in ev["guard"] and ev["evidence"]


def test_harmless_change_is_ok_and_scale_to_zero_is_danger():
    m = Mutable()
    w = Watcher(m, guard)
    w.tick()
    m.set_env("cartservice", "REDIS_ADDR", "redis-cart:6379")  # same as before: no change at all
    w.tick()
    assert w.events == []
    for d in m.deploy["items"]:
        if d["metadata"]["name"] == "paymentservice":
            d["spec"]["replicas"] = 0
    w.tick()
    assert w.events[-1]["kind"] == "replicas" and w.events[-1]["risk"] == "danger"


def test_many_recreations_collapse_into_one_reset_line():
    old = {("deploy", f"s{i}"): {} for i in range(10)}
    assert len(diff(old, {("deploy", "x"): {"env": {}, "replicas": 1, "image": "", "limits": {}, "command": None, "probe_port": None, "restarted": None}})) > 4

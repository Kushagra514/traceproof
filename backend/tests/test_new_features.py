"""Verify-now, error-signal grouping, and the synthetic probe."""
import os

from collect.bundle import Replay, load
from collect.kube import Evidence
from grouping import group, upstream_of
from probe import Probe
from verify import verify

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")


class FakeKube:
    def __init__(self, out, rc=0):
        self.out, self.rc, self.calls = out, rc, []

    def run(self, *args):
        from collect.kube import validate
        validate(list(args))
        self.calls.append(args)
        return Evidence(id="e1", cmd="kubectl " + " ".join(args), stdout=self.out, stderr="" if self.rc == 0 else "boom", rc=self.rc, ts="2026-12-07T00:00:00Z")


def test_verify_finds_the_fact_despite_formatting():
    k = FakeKube('{"spec": {"replicas": 0}}')
    assert verify(k, "kubectl get deploy -o json", "paymentservice: spec.replicas = 0", "replicas = 0")["status"] == "still_true"


def test_verify_says_when_the_fact_is_gone():
    k = FakeKube('{"spec": {"replicas": 1}}')
    assert verify(k, "kubectl get deploy -o json", "", "replicas = 0")["status"] == "not_found"


def test_verify_refuses_writes_and_non_kubectl():
    assert verify(FakeKube(""), "kubectl delete pod x")["status"] == "blocked"
    assert verify(FakeKube(""), "rm -rf /")["status"] == "not_runnable"


def test_upstream_is_transitive():
    assert upstream_of("redis-cart") == {"cartservice", "frontend", "checkoutservice"}


def test_grouping_on_real_f12_names_cause_and_symptoms():
    p = os.path.join(ROOT, "fixtures", "F12.json.gz")
    from narrow import narrow
    g = group(narrow(Replay(load(p))), "cartservice", probe_failures=2)
    assert g["cause"] == "cartservice" and "frontend" in g["symptom_services"] and g["signals"] >= 3
    assert any(i["kind"] == "probe" for i in g["items"])


def test_probe_triggers_once_after_two_failures_and_respects_cooldown():
    seq = iter([{"ok": True, "status": 200}, {"ok": False, "status": 500}, {"ok": False, "status": 500}, {"ok": False, "status": 500}])
    fired = []
    pr = Probe(lambda fails, last: fired.append(fails), check=lambda: next(seq))
    for _ in range(4):
        pr.tick()
    assert fired == [2]  # second failure in a row triggers; the third is inside the cool-down

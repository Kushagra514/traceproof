import subprocess

import pytest

from collect.kube import BlockedCommand, Kube, validate


class FakeProc:
    def __init__(self, out="ok", rc=0):
        self.stdout, self.stderr, self.returncode = out, "", rc


def fake_runner(out="ok"):
    calls = []

    def run(cmd, **kw):
        calls.append((cmd, kw))
        return FakeProc(out)

    run.calls = calls
    return run


@pytest.mark.parametrize("args", [
    ["get", "pods"],
    ["get", "deploy", "cartservice", "-o", "json"],
    ["describe", "pod", "cartservice-abc"],
    ["logs", "deploy/frontend", "--since=5m"],
    ["events", "--all-namespaces"],
    ["top", "pods"],
    ["rollout", "history", "deploy/cartservice", "--revision=2"],
    ["rollout", "status", "deploy/cartservice"],
])
def test_reads_are_allowed(args):
    validate(args)


@pytest.mark.parametrize("args", [
    [], ["delete", "pod", "x"], ["apply", "-f", "x.yaml"], ["scale", "deploy/x", "--replicas=0"],
    ["set", "env", "deploy/x", "A=b"], ["patch", "svc/x", "-p", "{}"], ["exec", "pod", "--", "sh"],
    ["rollout", "undo", "deploy/x"], ["rollout", "restart", "deploy/x"], ["rollout"],
    ["edit", "deploy/x"], ["port-forward", "svc/x", "80"], ["cp", "a", "b"], ["label", "pod", "a=b"],
])
def test_writes_are_blocked(args):
    with pytest.raises(BlockedCommand):
        validate(args)


@pytest.mark.parametrize("args", [
    ["get", "secrets"], ["get", "secret", "db"], ["get", "pods,secrets"], ["get", "secrets/db"],
    ["get", "pods", "--token=abc"], ["get", "pods", "--as=admin"], ["get", "pods", "--server=https://x"],
    ["get", "pods", "-w"], ["logs", "deploy/x", "-f"], ["get", "--raw", "/api"], ["get", "pods", "--kubeconfig=/tmp/x"],
])
def test_dangerous_flags_and_secrets_are_blocked(args):
    with pytest.raises(BlockedCommand):
        validate(args)


def test_evidence_has_rerunnable_cmd_and_sequential_ids():
    k = Kube(runner=fake_runner("hello"))
    e1 = k.run("get", "pods")
    e2 = k.run("logs", "deploy/frontend", "--since=5m")
    assert (e1.id, e2.id) == ("e1", "e2")
    assert e1.cmd == "kubectl get pods"
    assert e2.cmd == "kubectl logs deploy/frontend --since=5m"
    assert e1.stdout == "hello" and e1.rc == 0 and e1.ts.endswith("Z")


def test_no_shell_and_arguments_are_not_interpreted():
    r = fake_runner()
    Kube(runner=r).run("get", "pods", "; rm -rf /")
    cmd, kw = r.calls[0]
    assert kw["shell"] is False and cmd == ["kubectl", "get", "pods", "; rm -rf /"]


def test_kubeconfig_goes_in_environment_not_arguments():
    r = fake_runner()
    Kube(kubeconfig="/tmp/reader.kubeconfig", runner=r).run("get", "pods")
    cmd, kw = r.calls[0]
    assert kw["env"]["KUBECONFIG"] == "/tmp/reader.kubeconfig" and "--kubeconfig" not in cmd


def test_blocked_command_is_not_executed_or_counted():
    r = fake_runner()
    k = Kube(runner=r)
    with pytest.raises(BlockedCommand):
        k.run("delete", "pod", "x")
    assert r.calls == [] and k.run("get", "pods").id == "e1"


def test_big_output_is_truncated():
    from collect.kube import MAX_BYTES
    e = Kube(runner=fake_runner("x" * (MAX_BYTES + 100))).run("get", "pods")
    assert e.truncated and len(e.stdout) == MAX_BYTES


def test_timeout_becomes_evidence_not_a_crash():
    def slow(cmd, **kw):
        raise subprocess.TimeoutExpired(cmd, 30)

    e = Kube(runner=slow).run("get", "pods")
    assert e.rc == 124 and "timed out" in e.stderr

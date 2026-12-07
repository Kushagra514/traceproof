"""port_mismatch and policy_blocks on small hand-made cluster states (no cluster needed)."""
import json

from checks import CHECKS
from collect.bundle import Replay


def dep(name, port=None, env=None, labels=None):
    c = {"name": "server", "env": [{"name": k, "value": v} for k, v in (env or {}).items()]}
    if port:
        c["ports"] = [{"containerPort": port}]
    return {"metadata": {"name": name}, "spec": {"template": {"metadata": {"labels": labels or {"app": name}}, "spec": {"containers": [c]}}}}


def svc(name, port, target=None):
    return {"metadata": {"name": name}, "spec": {"selector": {"app": name}, "ports": [{"port": port, "targetPort": target or port}]}}


def src(deploys, svcs, netpols=None):
    out = lambda o: {"stdout": json.dumps(o), "stderr": "", "rc": 0, "ts": ""}  # noqa: E731
    cmds = {"kubectl get deploy -o json": out({"items": deploys}), "kubectl get svc -o json": out({"items": svcs})}
    if netpols is not None:
        cmds["kubectl get networkpolicy -o json"] = out({"items": netpols})
    return Replay({"meta": {"taken_at": "2026-12-07T10:00:00Z"}, "cmds": cmds})


PM = CHECKS["port_mismatch"]
PB = CHECKS["policy_blocks"]


def test_target_port_not_a_pod_port_is_confirmed():
    r = PM(src([dep("api", 8080)], [svc("api", 8080, 8081)]), "api")
    assert r.label == "confirmed" and "8081" in r.summary


def test_named_target_port_that_matches_is_fine():
    d = dep("api", 8080)
    d["spec"]["template"]["spec"]["containers"][0]["ports"][0]["name"] = "http"
    s = svc("api", 80)
    s["spec"]["ports"][0]["targetPort"] = "http"
    assert PM(src([d], [s]), "api").label == "ruled_out"


def test_all_callers_dial_a_port_the_service_lacks():
    r = PM(src([dep("api", 5050), dep("web", env={"API_ADDR": "api:5050"})], [svc("api", 5000, 5050)]), "api")
    assert r.label == "confirmed" and "5000" in r.summary


def test_one_caller_with_a_typo_does_not_blame_the_service():
    # Two callers agree with the Service; the odd one's own setting is wrong, which env_diff covers.
    ds = [dep("api", 3550), dep("web", env={"API_ADDR": "api:3551"}), dep("job", env={"API_ADDR": "api:3550"})]
    assert PM(src(ds, [svc("api", 3550)]), "api").label == "ruled_out"


def test_similar_service_name_is_not_a_caller():
    # "api-x:9" points at a different host, not at api
    assert PM(src([dep("api", 80), dep("web", env={"A": "api-x:9"})], [svc("api", 80)]), "api").label == "ruled_out"


def test_healthy_ports_are_ruled_out():
    assert PM(src([dep("api", 80), dep("web", env={"A": "api:80"})], [svc("api", 80)]), "api").label == "ruled_out"


def netpol(target, allow_from):
    return {"metadata": {"name": f"only-{'-'.join(allow_from)}"}, "spec": {"podSelector": {"matchLabels": {"app": target}}, "policyTypes": ["Ingress"],
            "ingress": [{"from": [{"podSelector": {"matchLabels": {"app": a}}} for a in allow_from]}]}}


def shop():
    return [dep("cart", 7070), dep("web", env={"CART": "cart:7070"}), dep("checkout", env={"CART": "cart:7070"})]


def test_policy_that_shuts_out_a_caller_is_confirmed():
    r = PB(src(shop(), [svc("cart", 7070)], [netpol("cart", ["web"])]), "cart")
    assert r.label == "confirmed" and "checkout" in r.summary


def test_policy_that_allows_every_caller_is_ruled_out():
    assert PB(src(shop(), [svc("cart", 7070)], [netpol("cart", ["web", "checkout"])]), "cart").label == "ruled_out"


def test_policy_for_other_pods_is_ignored():
    assert PB(src(shop(), [svc("cart", 7070)], [netpol("other", ["web"])]), "cart").label == "ruled_out"


def test_old_snapshot_without_policies_is_not_checked():
    assert PB(src(shop(), [svc("cart", 7070)]), "cart").label == "not_checked"

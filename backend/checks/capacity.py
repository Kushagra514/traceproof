from __future__ import annotations

import re

from checks.base import CONFIRMED, INCONCLUSIVE, RULED_OUT, CheckResult, deploy_of, ev


def replicas_zero(src, service: str, ctx=None) -> CheckResult:
    ed, d = deploy_of(src, service)
    if d is None:
        return CheckResult("replicas_zero", service, INCONCLUSIVE, "Deployment not found.", [ev(ed, "no such deployment")])
    n = d["spec"].get("replicas")
    if n == 0:
        return CheckResult("replicas_zero", service, CONFIRMED, f"{service} is scaled to 0 replicas, so nothing is running.", [ev(ed, f"{service}: spec.replicas = 0", "replicas = 0")])
    return CheckResult("replicas_zero", service, RULED_OUT, f"{service} has {n} replica(s) configured.", [ev(ed, f"{service}: spec.replicas = {n}")])


def _milli(s: str) -> float:
    return float(s[:-1]) if s.endswith("m") else float(s) * 1000


def limits_from_history(text: str) -> dict:
    """{'cpu': '200m', 'memory': '128Mi'} from `rollout history --revision=N` output (the Limits: block)."""
    out, inside = {}, False
    for line in text.splitlines():
        if line.strip() == "Limits:":
            inside = True
            continue
        if inside:
            m = re.match(r"^\s+(cpu|memory):\t(\S+)$", line)
            if m:
                out[m.group(1)] = m.group(2)
            else:
                inside = False
    return out


def resource_limits(src, service: str, ctx=None) -> CheckResult:
    """Is the service starved of CPU? Confirmed when (a) a pod uses >=80% of its own CPU limit, or
    (b) the last rollout cut the CPU limit to half or less AND the new pod is unhealthy (not Ready / restarting)."""
    from checks.base import pods_of
    ed, d = deploy_of(src, service)
    lim = ((d or {}).get("spec", {}).get("template", {}).get("spec", {}).get("containers", [{}])[0].get("resources", {}).get("limits", {})).get("cpu")
    if not lim:
        return CheckResult("resource_limits", service, RULED_OUT, "No CPU limit set, so no throttling.", [ev(ed, "no cpu limit")])
    evid = [ev(ed, f"cpu limit: {lim}", lim)]
    # (a) usage near the limit, per pod, against that pod's own limit
    top = src.run("top", "pods")
    ep, pods = pods_of(src, service)
    usage = {}
    for line in top.stdout.splitlines():
        m = re.match(r"^(\S+)\s+(\d+m?)\s", line)
        if m:
            usage[m.group(1)] = m.group(2)
    for p in pods:
        name = p["metadata"]["name"]
        plim = p["spec"]["containers"][0].get("resources", {}).get("limits", {}).get("cpu")
        if plim and name in usage and _milli(usage[name]) / _milli(plim) >= 0.8:
            return CheckResult("resource_limits", service, CONFIRMED, f"{name} uses {usage[name]} of its {plim} CPU limit: it is throttled.",
                               evid + [ev(top, f"{name} cpu usage: {usage[name]} (limit {plim})", usage[name])])
    # (b) the last rollout cut the CPU limit and the new pod is unhealthy
    h = src.run("rollout", "history", f"deploy/{service}")
    revs = sorted(int(r) for r in re.findall(r"^(\d+)\s", h.stdout, re.M))
    if len(revs) >= 2:
        new = src.run("rollout", "history", f"deploy/{service}", f"--revision={revs[-1]}")
        old = src.run("rollout", "history", f"deploy/{service}", f"--revision={revs[-2]}")
        ln, lo = limits_from_history(new.stdout).get("cpu"), limits_from_history(old.stdout).get("cpu")
        if ln and lo and _milli(ln) * 2 <= _milli(lo):
            sick = [p for p in pods if not p["metadata"].get("deletionTimestamp") and any(
                (not c.get("ready")) or c.get("restartCount", 0) >= 1 for c in p.get("status", {}).get("containerStatuses", []))]
            if sick:
                c = sick[0]["status"]["containerStatuses"][0]
                return CheckResult("resource_limits", service, CONFIRMED,
                                   f"Revision {revs[-1]} cut the CPU limit from {lo} to {ln}, and the new pod is unhealthy (ready={c.get('ready')}, restarts={c.get('restartCount')}).",
                                   [ev(new, f"cpu limit: {ln}", ln), ev(old, f"cpu limit: {lo}", lo),
                                    ev(ep, f"{sick[0]['metadata']['name']}: ready={c.get('ready')}, restarts={c.get('restartCount')}", f"restarts={c.get('restartCount')}")])
    if top.rc != 0:
        return CheckResult("resource_limits", service, INCONCLUSIVE, "No CPU usage available (metrics-server) and no limit change found.", evid)
    return CheckResult("resource_limits", service, RULED_OUT, "CPU use is well below the limit and the limit was not cut.", evid + [ev(top, "pod cpu usage: " + ", ".join(f"{k.split('-')[0]}={v}" for k, v in list(usage.items())[:4]))])

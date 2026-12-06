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


def resource_limits(src, service: str, ctx=None) -> CheckResult:
    """Is the container using (almost) all of its CPU limit, i.e. being throttled?"""
    ed, d = deploy_of(src, service)
    lim = ((d or {}).get("spec", {}).get("template", {}).get("spec", {}).get("containers", [{}])[0].get("resources", {}).get("limits", {})).get("cpu")
    if not lim:
        return CheckResult("resource_limits", service, RULED_OUT, "No CPU limit set, so no throttling.", [ev(ed, "no cpu limit")])
    top = src.run("top", "pods")
    use = None
    for line in top.stdout.splitlines():
        m = re.match(rf"^({re.escape(service)}-\S+)\s+(\d+m?)\s", line)
        if m:
            use = m.group(2)
    if top.rc != 0 or use is None:
        return CheckResult("resource_limits", service, INCONCLUSIVE, "No CPU usage available (metrics-server).", [ev(ed, f"cpu limit: {lim}", lim)])
    ratio = _milli(use) / _milli(lim)
    evid = [ev(ed, f"cpu limit: {lim}", lim), ev(top, f"{service} cpu usage: {use}", use)]
    if ratio >= 0.8:
        return CheckResult("resource_limits", service, CONFIRMED, f"{service} uses {use} of its {lim} CPU limit ({ratio:.0%}), so it is throttled.", evid)
    return CheckResult("resource_limits", service, RULED_OUT, f"{service} uses {use} of its {lim} CPU limit ({ratio:.0%}): not throttled.", evid)

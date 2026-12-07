from __future__ import annotations

import re

from checks.base import CONFIRMED, INCONCLUSIVE, NOT_CHECKED, RULED_OUT, CheckResult, ev, get_json


def parse_env(text: str) -> dict:
    """Environment variables from `kubectl rollout history ... --revision=N` output."""
    env, inside = {}, False
    for line in text.splitlines():
        if line.strip() == "Environment:":
            inside = True
            continue
        if inside:
            m = re.match(r"^\s+([A-Za-z0-9_]+):\t(.*)$", line)
            if m:
                env[m.group(1)] = m.group(2)
            else:
                inside = False
    return env


def broken_reference(value: str, services: dict):
    """If value looks like host:port, say what is wrong with it (None if fine)."""
    m = re.match(r"^([a-z0-9][a-z0-9.-]*):(\d+)$", value.strip())
    if not m:
        return None
    host, port = m.group(1).split(".")[0], int(m.group(2))
    if host not in services:
        return f"no Service named '{host}' exists (Services: {', '.join(sorted(services))})", host
    if port not in services[host]:
        return f"Service '{host}' does not listen on port {port} (it listens on {sorted(services[host])})", f"{host}:{port}"
    return None


def env_diff(src, service: str, ctx=None) -> CheckResult:
    """Did the last rollout change an environment variable to something that cannot work?"""
    h = src.run("rollout", "history", f"deploy/{service}")
    revs = sorted(int(r) for r in re.findall(r"^(\d+)\s", h.stdout, re.M))
    if h.rc != 0:  # a failed read proves nothing: never turn it into "ruled out"
        return CheckResult("env_diff", service, NOT_CHECKED, f"Could not read the rollout history: {(h.stderr or 'error').strip()[:120]}", [ev(h, (h.stderr or "error").strip())])
    if len(revs) < 2:
        return CheckResult("env_diff", service, RULED_OUT, "Only one revision: the settings never changed.",
                           [ev(h, f"revisions: {revs or 'none'}")])
    new = src.run("rollout", "history", f"deploy/{service}", f"--revision={revs[-1]}")
    old = src.run("rollout", "history", f"deploy/{service}", f"--revision={revs[-2]}")
    en, eo = parse_env(new.stdout), parse_env(old.stdout)
    changed = {k: (eo.get(k), v) for k, v in en.items() if eo.get(k) != v}
    if not changed:
        return CheckResult("env_diff", service, RULED_OUT, f"Revision {revs[-1]} did not change any environment variable.",
                           [ev(new, "no environment difference vs previous revision")])
    es, sv = get_json(src, "get", "svc", "-o", "json")
    services = {i["metadata"]["name"]: {p["port"] for p in i["spec"].get("ports", [])} for i in sv.get("items", [])}
    for k, (before, after) in changed.items():
        bad = broken_reference(after, services)
        if bad:
            why, token = bad
            evid = [ev(new, f"{k}: {after}", after.split(":")[0] if token not in after else token),
                    ev(old, f"{k}: {before}"), ev(es, why)]
            lg = src.run("logs", f"deploy/{service}", "--since=10m", "--tail=300")
            line = next((ln for ln in lg.stdout.splitlines() if token.split(":")[0] in ln), None)
            if line:
                i = line.find(token.split(":")[0])
                evid.append(ev(lg, line[max(0, i - 120):i + 80], token.split(":")[0]))
            return CheckResult("env_diff", service, CONFIRMED,
                               f"Revision {revs[-1]} changed {k} from '{before}' to '{after}': {why}.", evid)
    k, (before, after) = next(iter(changed.items()))
    return CheckResult("env_diff", service, INCONCLUSIVE,
                       f"{k} changed ('{before}' -> '{after}') but the new value looks valid.",
                       [ev(new, f"{k}: {after}"), ev(old, f"{k}: {before}")])

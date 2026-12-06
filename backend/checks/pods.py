from __future__ import annotations

from checks.base import CONFIRMED, INCONCLUSIVE, RULED_OUT, CheckResult, container_statuses, deploy_of, ev, get_json, pods_of


RECENT_MIN = 15


def _terminated(cs, src=None):
    """Most recent termination of a container: dict or None. With src, ignore terminations older than
    RECENT_MIN minutes (an old OOM must not be blamed for a new incident)."""
    t = cs.get("lastState", {}).get("terminated") or cs.get("state", {}).get("terminated")
    if t and src is not None and t.get("finishedAt"):
        from datetime import datetime, timedelta, timezone
        fin = datetime.strptime(t["finishedAt"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        if src.now() - fin > timedelta(minutes=RECENT_MIN):
            return None
    return t


def oom_killed(src, service: str, ctx=None) -> CheckResult:
    ep, pods = pods_of(src, service)
    if not pods:
        return CheckResult("oom_killed", service, INCONCLUSIVE, "No pods found.", [ev(ep, "no pods with app=" + service)])
    for p in pods:
        for cs in container_statuses(p):
            t = _terminated(cs, src)
            if t and t.get("reason") == "OOMKilled":
                ed, d = deploy_of(src, service)
                lim = (d or {}).get("spec", {}).get("template", {}).get("spec", {}).get("containers", [{}])[0].get("resources", {}).get("limits", {})
                evid = [ev(ep, f"{p['metadata']['name']}: container {cs['name']} terminated reason=OOMKilled exitCode={t.get('exitCode')} restarts={cs.get('restartCount')}", "OOMKilled")]
                if lim:
                    evid.append(ev(ed, f"memory limit: {lim.get('memory')}", str(lim.get("memory"))))
                return CheckResult("oom_killed", service, CONFIRMED, f"{service} was killed for using more memory than its limit ({lim.get('memory')}).", evid)
    return CheckResult("oom_killed", service, RULED_OUT, "No container was OOMKilled.", [ev(ep, "no OOMKilled termination in pod status")])


def crash_loop(src, service: str, ctx=None) -> CheckResult:
    ep, pods = pods_of(src, service)
    if not pods:
        return CheckResult("crash_loop", service, INCONCLUSIVE, "No pods found.", [ev(ep, "no pods with app=" + service)])
    for p in pods:
        for cs in container_statuses(p):
            w = cs.get("state", {}).get("waiting", {})
            t = _terminated(cs, src)
            if w.get("reason") == "CrashLoopBackOff" or (cs.get("restartCount", 0) >= 3 and t and t.get("exitCode", 0) != 0):
                code = t.get("exitCode") if t else "?"
                evid = [ev(ep, f"{p['metadata']['name']}: {w.get('reason') or 'restarting'}, exitCode={code}, restarts={cs.get('restartCount')}", w.get("reason") or "restarting")]
                ed, d = deploy_of(src, service)
                cmd = (d or {}).get("spec", {}).get("template", {}).get("spec", {}).get("containers", [{}])[0].get("command")
                if cmd:
                    evid.append(ev(ed, f"container command overridden: {cmd}", str(cmd)))
                return CheckResult("crash_loop", service, CONFIRMED, f"{service} keeps crashing (exit code {code}).", evid)
    return CheckResult("crash_loop", service, RULED_OUT, "Containers are not crash-looping.", [ev(ep, "no CrashLoopBackOff, restarts < 3")])


def image_pull(src, service: str, ctx=None) -> CheckResult:
    ep, pods = pods_of(src, service)
    for p in pods:
        for cs in container_statuses(p):
            w = cs.get("state", {}).get("waiting", {})
            if w.get("reason") in ("ImagePullBackOff", "ErrImagePull"):
                evid = [ev(ep, f"{p['metadata']['name']}: {w['reason']}, image {cs.get('image')}", w["reason"])]
                ee = src.run("get", "events", "--field-selector=type=Warning", "-o", "json")
                try:
                    import json
                    items = json.loads(ee.stdout).get("items", [])
                except Exception:
                    items = []
                for it in items:
                    if it.get("involvedObject", {}).get("name") == p["metadata"]["name"] and "pull" in it.get("message", "").lower() and it.get("type") == "Warning":
                        evid.append(ev(ee, it["message"], "not found" if "not found" in it["message"] else ""))
                        break
                return CheckResult("image_pull", service, CONFIRMED, f"A {service} pod cannot pull its image ({cs.get('image')}).", evid)
    return CheckResult("image_pull", service, RULED_OUT, "No pod is failing to pull its image.", [ev(ep, "no ImagePullBackOff / ErrImagePull")])


def rollout_stuck(src, service: str, ctx=None) -> CheckResult:
    ep, pods = pods_of(src, service)
    ee, events = get_json(src, "get", "events", "--field-selector=type=Warning", "-o", "json")
    for p in pods:
        if p["metadata"].get("deletionTimestamp"):
            continue
        for cs in container_statuses(p):
            if cs.get("state", {}).get("running") and not cs.get("ready"):
                name = p["metadata"]["name"]
                bad = next((i for i in events.get("items", []) if i.get("involvedObject", {}).get("name") == name
                            and i.get("reason") == "Unhealthy" and "Readiness" in i.get("message", "")), None)
                if not bad:
                    continue
                evid = [ev(ep, f"{name}: running but ready=false", "ready=false"), ev(ee, bad["message"][:200], "Readiness probe failed")]
                ed, d = deploy_of(src, service)
                c = (d or {}).get("spec", {}).get("template", {}).get("spec", {}).get("containers", [{}])[0]
                probe = (c.get("readinessProbe") or {})
                port = (probe.get("grpc") or probe.get("tcpSocket") or probe.get("httpGet") or {}).get("port")
                ports = [x.get("containerPort") for x in c.get("ports", [])]
                if port is not None and ports and port not in ports:
                    evid.append(ev(ed, f"readiness probe port {port}, but container listens on {ports}", f"probe port {port}"))
                return CheckResult("rollout_stuck", service, CONFIRMED, f"A new {service} pod is running but never becomes Ready (readiness probe fails).", evid)
    return CheckResult("rollout_stuck", service, RULED_OUT, "All running pods are Ready (or have no readiness failures).", [ev(ep, "no running-but-unready pod with readiness failures")])

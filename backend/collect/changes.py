"""Live change watcher (the 'change ledger'). Every few seconds it reads Deployments and Services (read-only),
compares them with the last snapshot, and records each change the moment it appears. Each change is judged by
Guard right away, so a bad change typed straight into the cluster is flagged within seconds, before customers notice."""
from __future__ import annotations

import json
import threading
import time
from datetime import datetime, timezone

IGNORE = {"jaeger", "loadgenerator"}
INTERVAL_S = 3


def _now():
    return datetime.now(timezone.utc).strftime("%H:%M:%S")


def snapshot(kube) -> dict:
    """{('deploy', name): {...fields}, ('svc', name): {...}} from two read-only commands."""
    out = {}
    e = kube.run("get", "deploy", "-o", "json")
    for it in (json.loads(e.stdout).get("items", []) if e.rc == 0 else []):
        n = it["metadata"]["name"]
        if n in IGNORE:
            continue
        c = (it["spec"]["template"]["spec"].get("containers") or [{}])[0]
        out[("deploy", n)] = {
            "env": {x["name"]: x.get("value") for x in c.get("env") or []},
            "replicas": it["spec"].get("replicas"),
            "image": c.get("image"),
            "limits": (c.get("resources") or {}).get("limits") or {},
            "command": c.get("command"),
            "probe_port": ((c.get("readinessProbe") or {}).get("grpc") or {}).get("port"),
            "restarted": (it["spec"]["template"]["metadata"].get("annotations") or {}).get("kubectl.kubernetes.io/restartedAt"),
        }
    e = kube.run("get", "svc", "-o", "json")
    for it in (json.loads(e.stdout).get("items", []) if e.rc == 0 else []):
        n = it["metadata"]["name"]
        if n in IGNORE or n == "kubernetes":
            continue
        out[("svc", n)] = {"selector": it["spec"].get("selector")}
    return out


def diff(old: dict, new: dict) -> list[dict]:
    """Changes between two snapshots. Each: {service, kind, what, before, after, guard_args (kubectl args or None)}."""
    ch = []
    for key, now in new.items():
        kind, name = key
        before = old.get(key)
        if before is None:
            if old:  # a brand-new object (not the first snapshot)
                ch.append({"service": name, "kind": "created", "what": f"{kind}/{name} created", "before": None, "after": None, "guard_args": None})
            continue
        if kind == "svc":
            if before["selector"] != now["selector"]:
                ch.append({"service": name, "kind": "selector", "what": "Service selector changed", "before": json.dumps(before["selector"]), "after": json.dumps(now["selector"]),
                           "guard_args": ["patch", "svc", name, "-p", json.dumps({"spec": {"selector": now["selector"]}})]})
            continue
        for k in sorted(set(before["env"]) | set(now["env"])):
            if before["env"].get(k) != now["env"].get(k):
                ch.append({"service": name, "kind": "env", "what": f"setting {k} changed", "before": f"{k}={before['env'].get(k)}", "after": f"{k}={now['env'].get(k)}",
                           "guard_args": ["set", "env", f"deploy/{name}", f"{k}={now['env'].get(k)}"] if now["env"].get(k) is not None else None})
        if before["replicas"] != now["replicas"]:
            ch.append({"service": name, "kind": "replicas", "what": "replica count changed", "before": str(before["replicas"]), "after": str(now["replicas"]),
                       "guard_args": ["scale", f"deploy/{name}", f"--replicas={now['replicas']}"]})
        if before["image"] != now["image"]:
            ch.append({"service": name, "kind": "image", "what": "image changed", "before": before["image"], "after": now["image"],
                       "guard_args": ["set", "image", f"deploy/{name}", f"server={now['image']}"]})
        if before["limits"] != now["limits"]:
            lim = ",".join(f"{k}={v}" for k, v in now["limits"].items())
            ch.append({"service": name, "kind": "limits", "what": "resource limits changed", "before": json.dumps(before["limits"]), "after": json.dumps(now["limits"]),
                       "guard_args": ["set", "resources", f"deploy/{name}", f"--limits={lim}"] if lim else None})
        if before["command"] != now["command"]:
            ch.append({"service": name, "kind": "command", "what": "start command changed", "before": json.dumps(before["command"]), "after": json.dumps(now["command"]), "guard_args": None,
                       "note": "the program's start command was overridden; watch for crashes"})
        if before["probe_port"] != now["probe_port"]:
            ch.append({"service": name, "kind": "probe", "what": "readiness check port changed", "before": str(before["probe_port"]), "after": str(now["probe_port"]), "guard_args": None,
                       "note": "if nothing listens on the new port, new pods never become Ready"})
        if before["restarted"] != now["restarted"]:
            ch.append({"service": name, "kind": "restart", "what": "rollout restart", "before": None, "after": None, "guard_args": None})
    for key in old:
        if key not in new and new:
            ch.append({"service": key[1], "kind": "deleted", "what": f"{key[0]}/{key[1]} deleted", "before": None, "after": None, "guard_args": None})
    return ch


RISK = {"block": "danger", "warn": "warning", "allow": "ok"}


class Watcher:
    """Polls the cluster; for each change runs Guard and appends an event to `events` (newest last)."""

    def __init__(self, kube, guard_fn, on_change=None):
        self.kube, self.guard_fn, self.on_change = kube, guard_fn, on_change
        self.events: list[dict] = []
        self.enabled, self._prev, self._n = False, None, 0

    def tick(self):
        snap = snapshot(self.kube)
        if not snap:
            return
        if self._prev is not None:
            changes = diff(self._prev, snap)
            # a reset deletes and re-creates everything: report it as one line, not dozens
            if sum(c["kind"] in ("created", "deleted") for c in changes) > 4:
                changes = [{"service": "cluster", "kind": "reset", "what": "many workloads deleted/re-created (reset)", "before": None, "after": None, "guard_args": None}]
            for c in changes:
                self._n += 1
                g = self.guard_fn(self.kube, c["guard_args"]) if c.get("guard_args") else None
                risk = RISK[g["verdict"]] if g else ("warning" if c.get("note") else "ok")
                ev = {"type": "change", "id": f"c{self._n}", "ts": _now(), "service": c["service"], "kind": c["kind"], "what": c["what"],
                      "diff": {"before": c["before"], "after": c["after"]} if c["before"] is not None or c["after"] is not None else None,
                      "risk": risk, "guard": (g["summary"] if g else c.get("note", "")), "evidence": (g["evidence"] if g else [])}
                self.events.append(ev)
                self.events = self.events[-200:]
                if self.on_change:
                    self.on_change(ev)
        self._prev = snap

    def _loop(self):
        while self.enabled:
            try:
                self.tick()
            except Exception:
                pass  # the watcher must never crash the API
            time.sleep(INTERVAL_S)

    def start(self):
        if not self.enabled:
            self.enabled = True
            threading.Thread(target=self._loop, daemon=True).start()

    def stop(self):
        self.enabled = False

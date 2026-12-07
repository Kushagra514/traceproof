"""Collect everything about the cluster in one JSON "bundle", and replay a saved bundle.

A bundle is {"meta": {...}, "cmds": {"kubectl ...": {"stdout","stderr","rc","ts"}}, "jaeger": {...}}.
Checks only ask for commands through `.run(*args)`. Live, that is `Kube`; offline, it is `Replay`, which
answers from a saved bundle. So the same check code runs on a real cluster and on a fixture.
Usage:  python -m collect.bundle F08 ../fixtures/F08.json
"""
from __future__ import annotations

import json
import re
import shlex
import sys
from datetime import datetime, timezone

from collect.kube import Evidence, Kube

SINCE = "10m"
TAIL = "300"


class Replay:
    """Same interface as Kube.run, answering from a saved bundle."""

    def __init__(self, bundle: dict):
        self.bundle, self._n = bundle, 0

    def run(self, *args: str) -> Evidence:
        cmd = "kubectl " + shlex.join(args)
        r = self.bundle["cmds"].get(cmd)
        self._n += 1
        if r is None:
            return Evidence(id=f"e{self._n}", cmd=cmd, stdout="", stderr="not in fixture", rc=127, ts="", args=list(args))
        return Evidence(id=f"e{self._n}", cmd=cmd, stdout=r["stdout"], stderr=r["stderr"], rc=r["rc"], ts=r["ts"], args=list(args))

    def now(self) -> datetime:
        """The moment the bundle was taken: 'recent' is judged against this, not against today."""
        return datetime.strptime(self.bundle["meta"]["taken_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)

    def json(self, *args: str) -> dict:
        e = self.run(*args)
        return json.loads(e.stdout) if e.rc == 0 and e.stdout.strip() else {}


def load(path: str) -> dict:
    import gzip
    with (gzip.open(path, "rt") if path.endswith(".gz") else open(path)) as f:
        return json.load(f)


def collect(kube: Kube, meta: dict | None = None, jaeger: dict | None = None) -> dict:
    cmds: dict[str, dict] = {}

    def go(*args: str) -> Evidence:
        e = kube.run(*args)
        cmds[e.cmd] = {"stdout": e.stdout, "stderr": e.stderr, "rc": e.rc, "ts": e.ts}
        return e

    for res in ("deploy", "pods", "svc", "endpoints", "rs"):
        go("get", res, "-o", "json")
    go("get", "networkpolicy", "-o", "json")
    go("get", "events", "--field-selector=type=Warning", "-o", "json")  # Warnings only: all events grow to MBs
    go("top", "pods")
    deploys = json.loads(cmds["kubectl get deploy -o json"]["stdout"]).get("items", [])
    for d in deploys:
        name = d["metadata"]["name"]
        h = go("rollout", "history", f"deploy/{name}")
        for rev in re.findall(r"^(\d+)\s", h.stdout, re.M):
            go("rollout", "history", f"deploy/{name}", f"--revision={rev}")
        go("logs", f"deploy/{name}", f"--since={SINCE}", f"--tail={TAIL}")
    return {
        "meta": {"taken_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), **(meta or {})},
        "cmds": cmds,
        "jaeger": jaeger or {},
    }


if __name__ == "__main__":
    fault, out = (sys.argv + ["live", "bundle.json"])[1:3]
    try:
        from collect.jaeger import error_summary
        jg = error_summary()
    except Exception as ex:  # Jaeger is optional
        jg = {"error": str(ex)}
    try:  # what a customer saw at this moment: lets scoring tell an outage from a latent risk
        from probe import check_once
        pr = check_once()
    except Exception as ex:
        pr = {"error": str(ex)}
    b = collect(Kube(), {"fault": fault, "probe": pr}, jg)
    import gzip
    with (gzip.open(out, "wt") if out.endswith(".gz") else open(out, "w")) as f:
        json.dump(b, f)
    print(f"{out}: {len(b['cmds'])} commands, {sum(len(v['stdout']) for v in b['cmds'].values())//1024} KB")

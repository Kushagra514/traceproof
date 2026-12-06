"""Read-only kubectl runner. The ONLY way the investigator touches the cluster.

Why it exists: every claim TraceProof makes must cite a command anyone can re-run (Evidence.cmd),
and the investigator must never be able to change the cluster. So:
  - only an allowlist of read verbs is accepted (get, describe, logs, events, top, rollout history/status)
  - no shell is used, so nothing can be injected through arguments
  - credential, server and follow/watch flags are refused
  - Secrets can't be read, and output is size-capped
Real safety also comes from the cluster side: run this with the `traceproof-reader` account (built-in `view` role).
"""
from __future__ import annotations

import os
import shlex
import subprocess
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone

ALLOWED_VERBS = {"get", "describe", "logs", "events", "top", "rollout"}
ALLOWED_ROLLOUT = {"history", "status"}
BLOCKED_FLAGS = {
    "--token", "--kubeconfig", "--server", "-s", "--context", "--cluster", "--user", "--as", "--as-group",
    "--raw", "-f", "--follow", "-w", "--watch", "--watch-only", "--insecure-skip-tls-verify",
    "--certificate-authority", "--client-certificate", "--client-key",
}
BLOCKED_RESOURCES = {"secret", "secrets"}
MAX_BYTES = 2_000_000
TIMEOUT_S = 30


class BlockedCommand(Exception):
    """Raised when a command is not on the read-only allowlist."""


@dataclass
class Evidence:
    id: str
    cmd: str            # the exact command, for the "re-run" button and citations
    stdout: str
    stderr: str
    rc: int
    ts: str             # when it ran (UTC, ISO 8601)
    truncated: bool = False
    seconds: float = 0.0
    args: list[str] = field(default_factory=list)


def validate(args: list[str]) -> None:
    """Raise BlockedCommand unless `args` (everything after the word kubectl) is a safe read."""
    if not args:
        raise BlockedCommand("empty command")
    verb = args[0]
    if verb not in ALLOWED_VERBS:
        raise BlockedCommand(f"verb '{verb}' is not allowed (read-only: {sorted(ALLOWED_VERBS)})")
    if verb == "rollout" and (len(args) < 2 or args[1] not in ALLOWED_ROLLOUT):
        raise BlockedCommand(f"'rollout {args[1] if len(args) > 1 else ''}' is not allowed (only {sorted(ALLOWED_ROLLOUT)})")
    for a in args[1:]:
        flag = a.split("=", 1)[0]
        if flag in BLOCKED_FLAGS:
            raise BlockedCommand(f"flag '{flag}' is not allowed")
        for part in a.lower().replace(",", "/").split("/"):
            if part in BLOCKED_RESOURCES:
                raise BlockedCommand("reading Secrets is not allowed")


class Kube:
    """Runs allowlisted kubectl commands and returns Evidence with sequential ids (e1, e2, ...)."""

    def __init__(self, kubeconfig: str | None = None, context: str | None = None, runner=subprocess.run):
        self.kubeconfig, self.context, self._run, self._n = kubeconfig, context, runner, 0

    def now(self) -> datetime:
        return datetime.now(timezone.utc)

    def run(self, *args: str) -> Evidence:
        args = list(args)
        validate(args)
        full = ["kubectl"] + args
        if self.context:
            full += ["--context", self.context]
        env = dict(os.environ)
        if self.kubeconfig:
            env["KUBECONFIG"] = self.kubeconfig
        t0 = time.time()
        try:
            p = self._run(full, capture_output=True, text=True, timeout=TIMEOUT_S, env=env, shell=False)
            out, err, rc = p.stdout, p.stderr, p.returncode
        except subprocess.TimeoutExpired:
            out, err, rc = "", f"timed out after {TIMEOUT_S}s", 124
        trunc = len(out.encode()) > MAX_BYTES
        if trunc:
            out = out.encode()[:MAX_BYTES].decode(errors="ignore")
        self._n += 1
        return Evidence(
            id=f"e{self._n}", cmd="kubectl " + shlex.join(args), stdout=out, stderr=err, rc=rc,
            ts=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), truncated=trunc,
            seconds=round(time.time() - t0, 2), args=args,
        )

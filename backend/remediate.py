"""The ONLY code that can change the cluster. Used only by POST /approve, after a human clicks Approve.
Flow: propose() -> dry-run (server side) -> human decision -> execute(). Everything is appended to audit.log.
Uses ADMIN_KUBECONFIG (separate from the read-only investigator's kubeconfig)."""
from __future__ import annotations

import json
import os
import pathlib
import subprocess
from datetime import datetime, timezone

AUDIT = pathlib.Path(__file__).resolve().parent.parent / "audit.log"
ADMIN_KUBECONFIG = os.environ.get("ADMIN_KUBECONFIG")


def audit(kind: str, **fields):
    with AUDIT.open("a") as f:
        f.write(json.dumps({"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "kind": kind, **fields}) + "\n")


def plan(check: str, service: str) -> dict | None:
    """Map a confirmed check to ONE reversible fix. Returns {title, args (kubectl args, no dry-run flag)}."""
    d = f"deploy/{service}"
    if check == "replicas_zero":
        return {"title": f"Scale {service} back to 1 replica", "args": ["scale", d, "--replicas=1"]}
    if check == "no_endpoints":
        return {"title": f"Point the {service} Service back at its pods", "args": ["patch", f"svc/{service}", "-p", json.dumps({"spec": {"selector": {"app": service}}})]}
    if check in ("env_diff", "oom_killed", "crash_loop", "image_pull", "rollout_stuck", "resource_limits", "cannot_schedule", "config_error"):
        return {"title": f"Roll {service} back to its previous revision", "args": ["rollout", "undo", d]}
    return None


def _run(args: list[str], dry: bool):
    env = dict(os.environ)
    if ADMIN_KUBECONFIG:
        env["KUBECONFIG"] = ADMIN_KUBECONFIG
    cmd = ["kubectl"] + args + (["--dry-run=server"] if dry else [])
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=60, env=env)
    return " ".join(cmd), (p.stdout + p.stderr).strip(), p.returncode


def dry_run(fix: dict) -> dict:
    cmd, out, rc = _run(fix["args"], True)
    audit("proposal", title=fix["title"], cmd=cmd, dry_run_output=out, rc=rc)
    return {"cmd": " ".join(["kubectl"] + fix["args"]), "dry_run": out, "ok": rc == 0}


def execute(fix: dict, decision: str, by: str = "human") -> dict:
    audit("decision", title=fix["title"], decision=decision, by=by)
    if decision != "approved":
        return {"executed": False, "output": "rejected"}
    cmd, out, rc = _run(fix["args"], False)
    audit("executed", cmd=cmd, output=out, rc=rc)
    return {"executed": rc == 0, "output": out}

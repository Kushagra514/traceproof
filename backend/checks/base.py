"""Shared pieces for checks. A check is a plain function: check(src, service, ctx) -> CheckResult.
`src` is a Kube (live) or Replay (fixture); both have .run(*args) and .json(*args).
Rule: the LABEL is decided here, in code. Gemini never sets it."""
from __future__ import annotations

import json
from dataclasses import dataclass, field

CONFIRMED, RULED_OUT, INCONCLUSIVE, NOT_CHECKED = "confirmed", "ruled_out", "inconclusive", "not_checked"


@dataclass
class CheckResult:
    check: str
    service: str
    label: str
    summary: str
    evidence: list[dict] = field(default_factory=list)  # {id, cmd, excerpt, highlight}

    def to_dict(self) -> dict:
        return {"check": self.check, "service": self.service, "label": self.label,
                "summary": self.summary, "evidence": self.evidence}


def ev(e, excerpt: str, highlight: str = "") -> dict:
    """Evidence item: the command that was run (re-runnable) and the part of its output that matters."""
    return {"id": e.id, "cmd": e.cmd, "excerpt": excerpt[:300], "highlight": highlight if highlight in excerpt else ""}


def get_json(src, *args):
    e = src.run(*args)
    try:
        return e, (json.loads(e.stdout) if e.rc == 0 and e.stdout.strip() else {})
    except json.JSONDecodeError:
        return e, {}


def pods_of(src, service: str):
    """(evidence, [pod dicts]) for pods labelled app=<service>."""
    e, d = get_json(src, "get", "pods", "-o", "json")
    return e, [p for p in d.get("items", []) if p["metadata"].get("labels", {}).get("app") == service]


def deploy_of(src, service: str):
    e, d = get_json(src, "get", "deploy", "-o", "json")
    for it in d.get("items", []):
        if it["metadata"]["name"] == service:
            return e, it
    return e, None


def container_statuses(pod: dict):
    return pod.get("status", {}).get("containerStatuses", [])

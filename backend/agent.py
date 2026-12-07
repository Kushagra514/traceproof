"""Gemini proposes, code decides.  brief -> hypotheses (function calls) -> checks (code sets labels) -> summary (needs evidence ids).
`investigate(src)` is a generator of event dicts (see contract.md). Falls back to the no-AI path if Gemini fails."""
from __future__ import annotations

import json
from datetime import datetime, timezone

from pydantic import BaseModel
from google.genai import types

import llm
from checks import CHECKS
from checks.base import CONFIRMED
from diagnose import PRIORITY, diagnose
from grouping import group
from impact import kind, user_impact
from narrow import brief, narrow
from topology import SERVICES, topology

MAX_ROUNDS = 3
MAX_HYPOTHESES = 5
DESCRIBE = {
    "env_diff": "did the last rollout change an environment variable to a host/port that cannot work",
    "oom_killed": "was a container killed for exceeding its memory limit",
    "crash_loop": "is a container crash-looping (exits right after start)",
    "image_pull": "can a pod not pull its image (bad tag)",
    "rollout_stuck": "is a new pod running but never Ready (readiness probe failing)",
    "replicas_zero": "is the deployment scaled to zero replicas",
    "resource_limits": "is the container using its whole CPU limit (throttled)",
    "no_endpoints": "does the Service have no endpoints although pods run (selector mismatch)",
    "cannot_schedule": "is a pod Pending because no node can take it (requests too big, nodeSelector/affinity)",
    "cannot_create": "does Kubernetes refuse to create its pods (quota, LimitRange, admission)",
    "config_error": "is a container stuck on a config error (missing Secret/ConfigMap, bad command)",
    "port_mismatch": "do the Service ports fail to line up (targetPort not a pod port, or callers dial a port the Service does not expose)",
    "policy_blocks": "does a NetworkPolicy block a known caller from reaching the service's pods",
    "change_before_errors": "did this service change BEFORE the first error (rules out later, unrelated changes)",
}
SYSTEM = (
    "You are an on-call SRE assistant for a Kubernetes shop (Online Boutique). You receive a short brief. "
    f"Propose up to {MAX_HYPOTHESES} hypotheses for what broke, most likely first, by calling run_check once per hypothesis. "
    "Always include one hypothesis that tests whether a recent change to another service is only a coincidence "
    "(check change_before_errors). You never decide results: code runs the check and reports confirmed / ruled_out / inconclusive. "
    "Checks: " + "; ".join(f"{k} = {v}" for k, v in DESCRIBE.items()) + ". A service that shows errors is often a victim; look at what it depends on and at what changed."
)


class Claim(BaseModel):
    text: str
    evidence: list[str]


class Verdict(BaseModel):
    cause_hypothesis: str  # id like "h1", or "none"
    summary: str
    claims: list[Claim]


def _ts() -> str:
    return datetime.now(timezone.utc).strftime("%H:%M:%S")


def _tool():
    return types.Tool(function_declarations=[types.FunctionDeclaration(
        name="run_check", description="Run one deterministic check on one service.",
        parameters_json_schema={"type": "object", "properties": {
            "service": {"type": "string", "enum": SERVICES + ["frontend"]},
            "check": {"type": "string", "enum": sorted(CHECKS)},
            "reason": {"type": "string", "description": "One sentence: what you suspect and why."}},
            "required": ["service", "check", "reason"]})])


def validate_claims(claims: list[dict], known_ids: set[str]):
    """Rule 2: keep only claims that cite at least one real evidence id. Others are returned as not_checked."""
    ok, dropped = [], []
    for c in claims:
        ids = [i for i in c.get("evidence", []) if i in known_ids]
        (ok if ids else dropped).append({"text": c["text"], "evidence": ids} if ids else {"text": c["text"], "label": "not_checked"})
    return ok, dropped


def investigate(src, use_ai: bool = True, probe_failures: int = 0, probe: dict | None = None):
    pre = src.run("get", "pods", "-o", "json")
    if pre.rc != 0:  # e.g. the reader token expired: every check would read nothing and quietly rule things out
        why = (pre.stderr or "error").strip()[:200]
        yield {"type": "stage", "ts": _ts(), "name": "error", "text": f"Cannot read the cluster: {why}. Renew access with cluster/reader-kubeconfig.sh."}
        yield {"type": "verdict", "ts": _ts(), "cause": None, "service": None, "summary": f"Not investigated: cannot read the cluster ({why}).", "claims": [], "kind": None, "impact": None}
        return
    n = narrow(src)
    ctx = {"first_error": n["first_error"]}
    yield {"type": "stage", "ts": _ts(), "name": "collect", "text": f"Read {len(n['services'])} services"}
    yield topology(n, None, _ts())
    text, redacted = brief(n)
    yield {"type": "stage", "ts": _ts(), "name": "narrow", "text": f"Brief {len(text.encode())} bytes, {redacted} secrets/IPs/emails redacted", "redacted": redacted}
    if n["first_error"]:
        yield {"type": "alert", "ts": _ts(), "title": "Errors detected", "service": max(n["services"], key=lambda s: n["services"][s]["errors"]), "err": 1.0, "source": "logs"}
    results, tin, tout, h_n, ncalls = {}, 0, 0, 0, 0
    ai_ok = use_ai
    hyps: dict[str, dict] = {}
    try:
        if not use_ai:
            raise RuntimeError("AI disabled")
        contents = [types.Content(role="user", parts=[types.Part(text=text)])]
        cfg = types.GenerateContentConfig(system_instruction=SYSTEM, tools=[_tool()],
                                          automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True))
        for rnd in range(MAX_ROUNDS):
            yield {"type": "stage", "ts": _ts(), "name": "hypothesize", "text": f"Asking Gemini (round {rnd + 1})"}
            resp, u = llm.generate(contents, cfg)
            tin, tout, ncalls = tin + u["in"], tout + u["out"], ncalls + 1
            calls = [p.function_call for p in resp.candidates[0].content.parts if p.function_call]
            if not calls:
                break
            contents.append(resp.candidates[0].content)
            replies = []
            for fc in calls[:MAX_HYPOTHESES]:
                a = dict(fc.args)
                svc, chk = a.get("service", ""), a.get("check", "")
                if chk not in CHECKS:
                    replies.append(types.Part.from_function_response(name="run_check", response={"error": "unknown check"}))
                    continue
                h_n += 1
                hid = f"h{h_n}"
                hyps[hid] = {"service": svc, "check": chk}
                yield {"type": "hypothesis", "id": hid, "ts": _ts(), "text": a.get("reason", ""), "rank": h_n, "service": svc, "check": chk}
                r = CHECKS[chk](src, svc, ctx)
                results[hid] = r
                yield {"type": "check_result", "hypothesis": hid, "ts": _ts(), "label": r.label, "summary": r.summary, "evidence": r.evidence}
                replies.append(types.Part.from_function_response(name="run_check", response={"label": r.label, "summary": r.summary}))
            contents.append(types.Content(role="user", parts=replies))
            if any(r.label == CONFIRMED and r.check != "change_before_errors" for r in results.values()):
                break
    except Exception as ex:  # Gemini unavailable
        ai_ok = False  # deterministic fallback below, still correct
        yield {"type": "stage", "ts": _ts(), "name": "fallback", "text": f"AI step skipped ({type(ex).__name__}); running all checks in code"}
        d = diagnose(src)
        top = d["confirmed"][:3]
        cause_s = top[0].service if top else None
        decoys = [CHECKS["change_before_errors"](src, c["service"], ctx) for c in n["changes"] if c["service"] != cause_s]
        for r in top + decoys:
            h_n += 1
            hid = f"h{h_n}"
            hyps[hid] = {"service": r.service, "check": r.check}
            results[hid] = r
            yield {"type": "hypothesis", "id": hid, "ts": _ts(), "text": f"{r.service}: {r.check}", "rank": h_n, "service": r.service, "check": r.check}
            yield {"type": "check_result", "hypothesis": hid, "ts": _ts(), "label": r.label, "summary": r.summary, "evidence": r.evidence}
    # Safety net: if none of Gemini's hypotheses was confirmed, sweep every service with every check in code.
    safety_net = False
    if not any(r.label == CONFIRMED and r.check != "change_before_errors" for r in results.values()):
        d = diagnose(src)
        if d["confirmed"]:
            safety_net = True
            yield {"type": "stage", "ts": _ts(), "name": "safety_net", "text": "None of the AI's hypotheses was confirmed; running every check on every service in code"}
            top = d["confirmed"][:3]
            decoys = [CHECKS["change_before_errors"](src, c["service"], ctx) for c in n["changes"] if c["service"] != top[0].service]
            for r in top + decoys:
                h_n += 1
                hid = f"h{h_n}"
                hyps[hid] = {"service": r.service, "check": r.check}
                results[hid] = r
                yield {"type": "hypothesis", "id": hid, "ts": _ts(), "text": f"{r.service}: {r.check} (found by the code sweep)", "rank": h_n, "service": r.service, "check": r.check}
                yield {"type": "check_result", "hypothesis": hid, "ts": _ts(), "label": r.label, "summary": r.summary, "evidence": r.evidence}
    # Cause = highest-priority confirmed result; code, not Gemini, decides.
    conf =[(hid, r) for hid, r in results.items() if r.label == CONFIRMED and r.check != "change_before_errors"]
    conf.sort(key=lambda hr: PRIORITY.index(hr[1].check) if hr[1].check in PRIORITY else 99)
    cause_id = conf[0][0] if conf else None
    cause_svc = conf[0][1].service if conf else None
    yield topology(n, cause_svc, _ts())
    known = {e["id"] for r in results.values() for e in r.evidence}
    summary, claims = "No check confirmed a cause. See inconclusive results.", []
    if cause_id:
        facts = [{"hypothesis": hid, "label": r.label, "summary": r.summary, "evidence": [{"id": e["id"], "excerpt": e["excerpt"]} for e in r.evidence]} for hid, r in results.items()]
        try:
            if not use_ai:
                raise RuntimeError("AI disabled")
            vcfg = types.GenerateContentConfig(system_instruction="Write the incident verdict from the check results only. Every claim needs evidence ids copied from the results. Do not invent facts.",
                                               response_mime_type="application/json", response_json_schema=Verdict.model_json_schema())
            resp, u = llm.generate(f"Confirmed cause hypothesis: {cause_id}\nResults:\n{json.dumps(facts)}", vcfg)
            tin, tout, ncalls = tin + u["in"], tout + u["out"], ncalls + 1
            v = Verdict.model_validate_json(resp.text)
            summary = v.summary
            claims, dropped = validate_claims([c.model_dump() for c in v.claims], known)
            if dropped:
                yield {"type": "stage", "ts": _ts(), "name": "explain", "text": f"{len(dropped)} claim(s) without evidence removed", "not_checked": dropped}
        except Exception:
            ai_ok = False
            r = results[cause_id]
            summary = r.summary
            claims = [{"text": r.summary, "evidence": [e["id"] for e in r.evidence]}]
        if not claims:  # Gemini cited nothing valid: fall back to the check's own summary
            r = results[cause_id]
            claims = [{"text": r.summary, "evidence": [e["id"] for e in r.evidence]}]
    imp = user_impact(src, probe, cause_svc)
    yield {"type": "verdict", "ts": _ts(), "cause": cause_id, "service": cause_svc, "summary": summary, "claims": claims,
           "kind": kind(imp) if cause_id else None, "impact": imp}
    yield {**group(n, cause_svc, probe_failures), "ts": _ts()}
    # Incident clock marks: when the cause changed, and when customers first saw errors (UTC, ISO).
    first = n["first_error"]
    cause_changes = [c["at"] for c in n["changes"] if c["service"] == cause_svc and (first is None or c["at"] <= first)]
    yield {"type": "marks", "ts": _ts(), "changed_at": max(cause_changes) if cause_changes else None, "first_error": first, "service": cause_svc}
    yield {"type": "usage", "ts": _ts(), "calls": ncalls, "tokens_in": tin, "tokens_out": tout, "ai_ok": ai_ok, "safety_net": safety_net}

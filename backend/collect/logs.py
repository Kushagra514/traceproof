"""Log lines -> (timestamp, level, message) and drain3 templates (similar lines grouped, numbers/ids masked)."""
from __future__ import annotations

import json
import re
from collections import Counter

from drain3 import TemplateMiner
from drain3.template_miner_config import TemplateMinerConfig

ISO = re.compile(r"(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2}:\d{2})")
ERR_WORDS = re.compile(r"\b(error|exception|fail(ed|ure)?|unable|refused|timed? ?out|unavailable|fatal|panic)\b", re.I)
SKIP_LEVEL = {"info", "debug", "trace", "information"}


def parse_line(line: str):
    """-> (ts 'YYYY-MM-DDTHH:MM:SSZ' or None, is_error, message)"""
    line = line.strip()
    if not line:
        return None, False, ""
    ts, level, msg = None, "", line
    if line.startswith("{"):
        try:
            d = json.loads(line)
            level = str(d.get("severity") or d.get("level") or "").lower()
            msg = str(d.get("error") or d.get("message") or d.get("msg") or line)
            if d.get("error") and d.get("message"):
                msg = f"{d['message']}: {d['error']}"
            raw = str(d.get("timestamp") or d.get("time") or d.get("ts") or "")
            m = ISO.search(raw)
            ts = f"{m.group(1)}T{m.group(2)}Z" if m else None
        except json.JSONDecodeError:
            pass
    else:
        m = ISO.search(line)
        if m:
            ts = f"{m.group(1)}T{m.group(2)}Z"
        if re.match(r"^(fail|crit|error):", line, re.I):
            level = "error"
    is_err = level in ("error", "fatal", "critical", "crit", "fail", "panic", "warning-error") or (
        level not in SKIP_LEVEL and level not in ("warn", "warning") and bool(ERR_WORDS.search(msg)))
    return ts, is_err, msg


def templates(messages: list[str], top: int = 3) -> list[tuple[str, int]]:
    """Top drain3 templates with counts."""
    cfg = TemplateMinerConfig()
    cfg.profiling_enabled = False
    tm = TemplateMiner(config=cfg)
    for m in messages:
        tm.add_log_message(m[:600])
    cl = sorted(tm.drain.clusters, key=lambda c: -c.size)[:top]
    return [(c.get_template()[:240], c.size) for c in cl]


def analyse(text: str) -> dict:
    """{"lines", "errors", "first_error", "templates": [(template, count)]} for one service's log text."""
    errs, first, n = [], None, 0
    for line in text.splitlines():
        ts, is_err, msg = parse_line(line)
        if not msg:
            continue
        n += 1
        if is_err:
            errs.append(msg)
            if ts and (first is None or ts < first):
                first = ts
    return {"lines": n, "errors": len(errs), "first_error": first, "templates": templates(errs) if errs else []}


def count_by_counter(msgs):  # small helper for tests
    return Counter(msgs)

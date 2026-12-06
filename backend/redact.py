"""Remove secrets and personal data BEFORE anything is sent to Gemini. Returns (clean_text, how_many_removed)."""
from __future__ import annotations

import re

PATTERNS = [
    ("KEY", re.compile(r"AIza[0-9A-Za-z_\-]{30,}")),
    ("TOKEN", re.compile(r"\b(?:ghp|gho|ghs|xox[abp]|sk)-[0-9A-Za-z_\-]{16,}")),
    ("JWT", re.compile(r"\beyJ[0-9A-Za-z_\-]{8,}\.[0-9A-Za-z_\-]{8,}\.[0-9A-Za-z_\-]{8,}")),
    ("BEARER", re.compile(r"(?i)\bbearer\s+[0-9A-Za-z._\-]{16,}")),
    ("SECRET", re.compile(r"(?i)\b(password|passwd|secret|api[_-]?key|token)(\"?\s*[:=]\s*\"?)[^\s\",}]{4,}")),
    ("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")),
    ("IP", re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b(?!:\d{2,5}\b)|\b(?:\d{1,3}\.){3}\d{1,3}(?=:\d{2,5}\b)")),
]


def redact(text: str) -> tuple[str, int]:
    n = 0
    for name, rx in PATTERNS:
        if name == "SECRET":
            text, k = rx.subn(lambda m: f"{m.group(1)}{m.group(2)}[REDACTED]", text)
        else:
            text, k = rx.subn(f"[{name}]", text)
        n += k
    return text, n

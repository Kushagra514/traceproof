"""'Verify now': re-run an evidence command live (read-only) and say whether the cited fact is still in the output.
This removes the 'verification tax': a judge or engineer checks a claim with one click instead of trusting it."""
from __future__ import annotations

import re
import shlex

from collect.kube import BlockedCommand, Kube


def _norm(s: str) -> str:
    """Make 'replicas = 0', '"replicas": 0' and 'REPLICAS:\t0' comparable."""
    s = s.lower().replace('"', "").replace("'", "")
    s = re.sub(r"\s+", "", s)
    return s.replace(":", "=")


def verify(kube: Kube, cmd: str, excerpt: str = "", highlight: str = "") -> dict:
    if not cmd.startswith("kubectl "):
        return {"ok": False, "status": "not_runnable", "text": "This evidence is not a kubectl command, so it cannot be re-run."}
    try:
        args = shlex.split(cmd)[1:]
        e = kube.run(*args)
    except (BlockedCommand, ValueError) as ex:
        return {"ok": False, "status": "blocked", "text": f"Refused: {ex}"}
    if e.rc != 0:
        return {"ok": False, "status": "error", "cmd": e.cmd, "ts": e.ts,
                "text": "This command does not work on today's cluster (it was probably reset or fixed since): " + (e.stderr or "command failed").strip()[:200]}
    key = highlight or excerpt
    found = bool(key) and _norm(key) in _norm(e.stdout)
    # show the line(s) around the fact, or the first lines
    lines = e.stdout.splitlines()
    hit = next((i for i, ln in enumerate(lines) if key and _norm(key) in _norm(ln)), None)
    snippet = "\n".join(lines[max(0, hit - 1): hit + 2]) if hit is not None else "\n".join(lines[:4])
    return {"ok": True, "status": "still_true" if found else "not_found", "cmd": e.cmd, "ts": e.ts, "seconds": e.seconds,
            "text": (f"Re-ran just now: '{key[:80]}' is still in the output." if found
                     else "Re-ran just now: the cited text is not in today's output (the cluster may have changed or been fixed)."),
            "snippet": snippet[:600]}

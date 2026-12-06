"""Tiny SQLite index of investigations + JSONL recording of every event (rule 7)."""
from __future__ import annotations

import json
import pathlib
import sqlite3

ROOT = pathlib.Path(__file__).resolve().parent.parent
RUNS = ROOT / "runs"
DB = ROOT / "traceproof.db"


def _db():
    c = sqlite3.connect(DB)
    c.execute("create table if not exists runs(id text primary key, started text, mode text, source text, cause text, seconds real)")
    return c


def record_start(run_id: str, mode: str, source: str, started: str):
    with _db() as c:
        c.execute("insert or replace into runs(id,started,mode,source) values(?,?,?,?)", (run_id, started, mode, source))
    RUNS.mkdir(exist_ok=True)
    (RUNS / f"{run_id}.jsonl").write_text("")


def append(run_id: str, ev: dict):
    with (RUNS / f"{run_id}.jsonl").open("a") as f:
        f.write(json.dumps(ev) + "\n")


def record_end(run_id: str, cause: str | None, seconds: float):
    with _db() as c:
        c.execute("update runs set cause=?, seconds=? where id=?", (cause, seconds, run_id))


def list_runs():
    with _db() as c:
        return [dict(zip(("id", "started", "mode", "source", "cause", "seconds"), r)) for r in c.execute("select * from runs order by started desc limit 50")]

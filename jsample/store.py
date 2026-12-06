"""SQLite persistence for sampled records and run metadata."""

import json
import sqlite3
from pathlib import Path


SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    run_id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,
    seed INTEGER NOT NULL,
    requested INTEGER NOT NULL,
    kept INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS samples (
    sample_id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER NOT NULL REFERENCES runs(run_id),
    label TEXT NOT NULL,
    payload TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_samples_run ON samples(run_id);
"""


def connect(path):
    """Open or create the sqlite file and make sure the schema exists."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(target)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def record_run(conn, source, seed, requested, records, field="label"):
    """Store one run row plus the sampled payloads, returning the run id."""
    kept = len(records)
    cursor = conn.execute(
        "INSERT INTO runs (source, seed, requested, kept) VALUES (?, ?, ?, ?)",
        (str(source), int(seed), int(requested), kept),
    )
    run_id = cursor.lastrowid
    rows = [
        (run_id, str(item.get(field, "unlabeled")), json.dumps(item, sort_keys=True))
        for item in records
    ]
    conn.executemany("INSERT INTO samples (run_id, label, payload) VALUES (?, ?, ?)", rows)
    conn.commit()
    return run_id


def label_histogram(conn, run_id):
    """Return label counts for a stored run, largest bucket first."""
    rows = conn.execute(
        "SELECT label, COUNT(*) AS total FROM samples WHERE run_id = ? "
        "GROUP BY label ORDER BY total DESC, label",
        (run_id,),
    ).fetchall()
    return {row["label"]: row["total"] for row in rows}


def recent_runs(conn, limit=10):
    """Return the newest runs, one dict per row."""
    rows = conn.execute(
        "SELECT run_id, source, seed, requested, kept FROM runs "
        "ORDER BY run_id DESC LIMIT ?",
        (limit,),
    ).fetchall()
    return [dict(row) for row in rows]

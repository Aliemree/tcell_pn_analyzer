"""
Persistent storage for analysis results using SQLite.
"""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime
from typing import Optional

_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "analysis_results.db")

_CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS analysis_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    txn_id TEXT,
    filename TEXT,
    mode TEXT NOT NULL,
    start_time TEXT,
    end_time TEXT,
    classification TEXT,
    root_cause TEXT,
    summary TEXT,
    pn_status TEXT,
    call_id TEXT,
    room_name TEXT,
    event_count INTEGER DEFAULT 0,
    result_json TEXT
);
"""

_INSERT = """
INSERT INTO analysis_history
    (txn_id, filename, mode, start_time, end_time, classification,
     root_cause, summary, pn_status, call_id, room_name, event_count, result_json)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
"""

_SELECT_ALL = """
SELECT id, created_at, txn_id, filename, mode, classification,
       pn_status, call_id, event_count, summary
FROM analysis_history
ORDER BY id DESC
LIMIT ?;
"""

_SELECT_BY_ID = """
SELECT * FROM analysis_history WHERE id = ?;
"""


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    return conn


def init_db() -> None:
    """Create the table if it doesn't exist."""
    with _get_conn() as conn:
        conn.execute(_CREATE_TABLE)


def save_result(
    *,
    txn_id: Optional[str] = None,
    filename: Optional[str] = None,
    mode: str = "txn",
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
    classification: Optional[str] = None,
    root_cause: Optional[str] = None,
    summary: Optional[str] = None,
    pn_status: Optional[str] = None,
    call_id: Optional[str] = None,
    room_name: Optional[str] = None,
    event_count: int = 0,
    result_json: Optional[str] = None,
) -> int:
    """Save an analysis result. Returns the row id."""
    with _get_conn() as conn:
        cur = conn.execute(_INSERT, (
            txn_id, filename, mode, start_time, end_time,
            classification, root_cause, summary, pn_status,
            call_id, room_name, event_count, result_json,
        ))
        return cur.lastrowid or 0


def get_history(limit: int = 50) -> list[dict]:
    """Get recent analysis history."""
    with _get_conn() as conn:
        rows = conn.execute(_SELECT_ALL, (limit,)).fetchall()
        return [dict(r) for r in rows]


def get_result_by_id(row_id: int) -> Optional[dict]:
    """Get a single result by id."""
    with _get_conn() as conn:
        row = conn.execute(_SELECT_BY_ID, (row_id,)).fetchone()
        return dict(row) if row else None


# Init on import
init_db()

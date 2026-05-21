"""
Persistent storage for analysis results using PostgreSQL.

Requires DATABASE_URL environment variable.
"""

from __future__ import annotations

import os
import warnings
from contextlib import contextmanager
from datetime import datetime, timedelta
from typing import Any, Optional

import psycopg2
import psycopg2.extras
import psycopg2.pool as _pool

# Load .env for local development (no-op if DATABASE_URL already in environment or file absent)
try:
    from dotenv import load_dotenv as _load_dotenv
    _load_dotenv()
except ImportError:
    pass

DATABASE_URL = os.environ.get("DATABASE_URL", "")

if not DATABASE_URL:
    warnings.warn(
        "DATABASE_URL is not set. Database operations will fail until configured. "
        "For local development, add DATABASE_URL to a .env file.",
        stacklevel=1,
    )

_DDL = """
CREATE TABLE IF NOT EXISTS analysis_history (
    id SERIAL PRIMARY KEY,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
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


_pool_instance: Optional[_pool.ThreadedConnectionPool] = None


def _get_pool() -> _pool.ThreadedConnectionPool:
    global _pool_instance
    if _pool_instance is None:
        _pool_instance = _pool.ThreadedConnectionPool(1, 5, DATABASE_URL)
    return _pool_instance


@contextmanager
def _conn():
    """Context manager that borrows a connection from the pool."""
    pool = _get_pool()
    conn = pool.getconn()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        pool.putconn(conn)


def _normalize_row(row: dict) -> dict:
    created_at = row.get("created_at")
    if isinstance(created_at, datetime):
        row["created_at"] = created_at.isoformat()
    return row


def init_db() -> None:
    """Create table if it does not exist."""
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute(_DDL)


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
    """Save an analysis result. Returns the new row id."""
    cols = (
        "txn_id, filename, mode, start_time, end_time, classification, "
        "root_cause, summary, pn_status, call_id, room_name, event_count, result_json"
    )
    sql = (
        f"INSERT INTO analysis_history ({cols}) "
        f"VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id;"
    )
    vals = (
        txn_id, filename, mode, start_time, end_time,
        classification, root_cause, summary, pn_status,
        call_id, room_name, event_count, result_json,
    )
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, vals)
            row = cur.fetchone()
            return row[0] if row else 0


def get_history(limit: int = 50) -> list[dict]:
    """Get recent analysis history."""
    sql = (
        "SELECT id, created_at, txn_id, filename, mode, classification, "
        "pn_status, call_id, event_count, summary "
        "FROM analysis_history ORDER BY id DESC LIMIT %s;"
    )
    with _conn() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql, (limit,))
            return [_normalize_row(dict(r)) for r in cur.fetchall()]


def get_result_by_id(row_id: int) -> Optional[dict]:
    """Get a single result by id."""
    with _conn() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT * FROM analysis_history WHERE id = %s;", (row_id,))
            row = cur.fetchone()
            return _normalize_row(dict(row)) if row else None


def delete_result(row_id: int) -> bool:
    """Delete a result by id. Returns True if a row was deleted."""
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM analysis_history WHERE id = %s;", (row_id,))
            return cur.rowcount > 0


def get_dashboard_stats() -> dict[str, Any]:
    """Aggregate stats for the dashboard endpoint. Uses a single connection for all 9 queries."""
    week_ago = datetime.now() - timedelta(days=7)

    with _conn() as conn:
        def _scalar(sql: str, params: tuple = ()) -> Any:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                return cur.fetchone()[0]

        def _rows(sql: str, params: tuple = ()) -> list[dict]:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(sql, params)
                return [_normalize_row(dict(r)) for r in cur.fetchall()]

        total = _scalar("SELECT COUNT(*) FROM analysis_history;")
        last7 = _scalar("SELECT COUNT(*) FROM analysis_history WHERE created_at >= %s;", (week_ago,))
        pn_count = _scalar("SELECT COUNT(*) FROM analysis_history WHERE classification LIKE '%%PN%%';")
        xmpp_count = _scalar("SELECT COUNT(*) FROM analysis_history WHERE classification LIKE '%%XMPP%%';")
        ice_media = _scalar(
            "SELECT COUNT(*) FROM analysis_history "
            "WHERE classification LIKE '%%ICE%%' OR classification LIKE '%%MEDIA%%';"
        )
        crash_count = _scalar("SELECT COUNT(*) FROM analysis_history WHERE classification LIKE '%%CRASH%%';")
        critical = _scalar(
            "SELECT COUNT(*) FROM analysis_history "
            "WHERE classification NOT IN ('CALL_SUCCESS','NORMAL_USER_TERMINATION') "
            "AND classification IS NOT NULL;"
        )

        top_root_causes = _rows(
            "SELECT classification, COUNT(*) AS cnt FROM analysis_history "
            "WHERE classification IS NOT NULL GROUP BY classification ORDER BY cnt DESC LIMIT 5;"
        )
        top_root_causes = [{"classification": r["classification"], "count": r["cnt"]} for r in top_root_causes]

        recent_rows = _rows(
            "SELECT id, created_at, txn_id, filename, mode, classification, "
            "pn_status, call_id, event_count, summary FROM analysis_history ORDER BY id DESC LIMIT 10;"
        )

    return {
        "total": total,
        "last7": last7,
        "pn_count": pn_count,
        "xmpp_count": xmpp_count,
        "ice_media": ice_media,
        "crash_count": crash_count,
        "critical": critical,
        "top_root_causes": top_root_causes,
        "recent_rows": recent_rows,
    }


def get_history_filtered(
    *,
    classification: Optional[str] = None,
    txn_id: Optional[str] = None,
    call_id: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    sort_col: str = "id",
    order: str = "DESC",
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any]:
    """Get history with filters. Returns {history, total_count, limit, offset}."""
    allowed_sorts = {"id", "created_at", "classification"}
    sort_col = sort_col if sort_col in allowed_sorts else "id"
    order = "ASC" if order.upper() == "ASC" else "DESC"

    conditions: list[str] = []
    params: list[Any] = []

    if classification:
        conditions.append("classification = %s")
        params.append(classification)
    if txn_id:
        conditions.append("txn_id LIKE %s")
        params.append(f"%{txn_id}%")
    if call_id:
        conditions.append("call_id LIKE %s")
        params.append(f"%{call_id}%")
    if start_date:
        conditions.append("created_at >= %s")
        params.append(start_date)
    if end_date:
        conditions.append("created_at <= %s")
        params.append(end_date)

    where = " AND ".join(conditions) if conditions else "TRUE"

    with _conn() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(f"SELECT COUNT(*) AS c FROM analysis_history WHERE {where};", params)
            total_count = cur.fetchone()["c"]
            cur.execute(
                f"SELECT id, created_at, txn_id, filename, mode, classification, "
                f"pn_status, call_id, event_count, summary "
                f"FROM analysis_history WHERE {where} "
                f"ORDER BY {sort_col} {order} LIMIT %s OFFSET %s;",
                params + [limit, offset],
            )
            history_list = [_normalize_row(dict(r)) for r in cur.fetchall()]

    return {
        "history": history_list,
        "total_count": total_count,
        "limit": limit,
        "offset": offset,
    }


try:
    init_db()
except Exception:
    pass

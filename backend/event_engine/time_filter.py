"""
Time Filter – filters events by optional start_time / end_time range.
Supports multiple timestamp formats including YYYY/MM/DD HH:mm:ss:SSS.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from models.schemas import LogEvent


def _parse_ts(ts: str) -> Optional[datetime]:
    """Parse VoIP log timestamps with multiple format support."""
    formats = [
        "%Y-%m-%d %H:%M:%S.%f",
        "%Y-%m-%d %H:%M:%S",
        "%Y/%m/%d %H:%M:%S:%f",
        "%Y/%m/%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S.%fZ",
        "%Y-%m-%dT%H:%M:%S.%f",
        "%m-%d %H:%M:%S.%f",
        "%H:%M:%S.%f",
        "%H:%M:%S",
    ]
    ts = ts.strip()
    # Normalize YYYY/MM/DD HH:mm:ss:SSS → YYYY-MM-DD HH:mm:ss.SSS
    if len(ts) >= 23 and ts[4] == '/' and ts[7] == '/' and ts[19] == ':':
        ts = ts[:10].replace('/', '-') + ' ' + ts[11:19] + '.' + ts[20:23]
    # Strip TZ offset
    if len(ts) > 5 and (ts[-5] == '+' or ts[-5] == '-') and ts[-4:].isdigit():
        ts = ts[:-5].strip()
    for fmt in formats:
        try:
            return datetime.strptime(ts, fmt)
        except ValueError:
            continue
    return None


def _parse_boundary(ts_str: str) -> Optional[datetime]:
    """Parse user-provided time boundary string."""
    if not ts_str:
        return None
    return _parse_ts(ts_str)


def filter_events_by_time(
    events: list[LogEvent],
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
) -> list[LogEvent]:
    """
    Filter events to only include those within [start_time, end_time].
    If no range provided, returns all events.
    """
    start_dt = _parse_boundary(start_time) if start_time else None
    end_dt = _parse_boundary(end_time) if end_time else None

    if start_dt is None and end_dt is None:
        return events

    filtered: list[LogEvent] = []
    for ev in events:
        ev_dt = _parse_ts(ev.timestamp)
        if ev_dt is None:
            # Keep events with unparseable timestamps (don't silently drop)
            filtered.append(ev)
            continue
        if start_dt and ev_dt < start_dt:
            continue
        if end_dt and ev_dt > end_dt:
            continue
        filtered.append(ev)

    return filtered

"""
Sessionizer – groups extracted events into call sessions.

Grouping strategy (priority order):
1. call_id  – if present in metadata
2. room_name – if present in metadata
3. Time clustering – events within ±30 seconds belong to same session
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta
from typing import Optional

from models.schemas import CallSession, LogEvent


# Maximum gap between events to be considered same session (seconds)
# VoIP calls can last many minutes, so we use a generous gap.
SESSION_GAP_SEC = 300


def _parse_ts(ts: str) -> Optional[datetime]:
    """Best-effort timestamp parsing."""
    formats = [
        "%Y-%m-%d %H:%M:%S.%f",
        "%Y-%m-%d %H:%M:%S",
        "%Y/%m/%d %H:%M:%S:%f",
        "%Y/%m/%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S.%fZ",
        "%Y-%m-%dT%H:%M:%S.%f",
        "%Y-%m-%dT%H:%M:%S",
        "%m-%d %H:%M:%S.%f",
        "%H:%M:%S.%f",
        "%H:%M:%S",
    ]
    ts = ts.strip()
    # Handle timezone offsets like +0300
    if len(ts) > 5 and (ts[-5] == '+' or ts[-5] == '-') and ts[-4:].isdigit():
        ts = ts[:-5].strip()
    # Normalize YYYY/MM/DD HH:mm:ss:SSS → YYYY-MM-DD HH:mm:ss.SSS
    if len(ts) >= 23 and ts[4] == '/' and ts[7] == '/' and ts[19] == ':':
        ts = ts[:10].replace('/', '-') + ' ' + ts[11:19] + '.' + ts[20:23]

    for fmt in formats:
        try:
            return datetime.strptime(ts, fmt)
        except ValueError:
            continue
    return None


def _get_event_key(event: LogEvent) -> Optional[str]:
    """Get grouping key from event metadata (call_id or room_name)."""
    cid = event.metadata.get("call_id")
    if cid:
        return f"call:{cid}"
    room = event.metadata.get("room_name")
    if room:
        return f"room:{room}"
    return None


def _merge_overlapping_keyed(keyed_sessions: dict[str, list[LogEvent]]) -> dict[str, list[LogEvent]]:
    """
    Merge keyed sessions that overlap in time.
    e.g. one session keyed by callId and another by roomName
    that are actually the same call.
    """
    keys = list(keyed_sessions.keys())
    if len(keys) <= 1:
        return keyed_sessions

    merged_into: dict[str, str] = {}  # key → canonical key

    for i in range(len(keys)):
        if keys[i] in merged_into:
            continue
        evs_i = keyed_sessions[keys[i]]
        start_i = _parse_ts(evs_i[0].timestamp)
        end_i = _parse_ts(evs_i[-1].timestamp)
        if not start_i or not end_i:
            continue
        for j in range(i + 1, len(keys)):
            if keys[j] in merged_into:
                continue
            evs_j = keyed_sessions[keys[j]]
            start_j = _parse_ts(evs_j[0].timestamp)
            end_j = _parse_ts(evs_j[-1].timestamp)
            if not start_j or not end_j:
                continue
            buffer = timedelta(seconds=SESSION_GAP_SEC)
            if (start_i <= end_j + buffer and end_i >= start_j - buffer):
                # Merge j into i
                evs_i.extend(evs_j)
                merged_into[keys[j]] = keys[i]

    # Remove merged keys
    for k in merged_into:
        del keyed_sessions[k]

    return keyed_sessions


_TERMINATION_EVENTS = {
    "CALL_TERMINATED", "CALL_FAILED",
}


def _merge_orphaned_terminations(sessions: list[CallSession]) -> list[CallSession]:
    """
    Merge sessions that contain ONLY termination events into the
    preceding session. This handles cases where a long call creates
    a time gap between active media and the termination events.
    """
    if len(sessions) <= 1:
        return sessions

    merged: list[CallSession] = []
    for session in sessions:
        event_types = {ev.event_type.value for ev in session.events}
        is_termination_only = event_types.issubset(_TERMINATION_EVENTS)

        if is_termination_only and merged:
            # Absorb into the previous session
            prev = merged[-1]
            prev.events.extend(session.events)
            prev.events.sort(key=lambda e: e.timestamp)
            # Inherit call_id / room_name if missing
            if not prev.call_id and session.call_id:
                prev.call_id = session.call_id
            if not prev.room_name and session.room_name:
                prev.room_name = session.room_name
        else:
            merged.append(session)

    return merged


def sessionize(events: list[LogEvent], platform: str = "unknown") -> list[CallSession]:
    """
    Group events into call sessions.

    Strategy:
    1. Events with the same call_id → same session
    2. Events with the same room_name → same session
    3. Remaining events grouped by time proximity (±30 sec)
    """
    if not events:
        return []

    # Phase 1: Group by explicit key (call_id / room_name)
    keyed_sessions: dict[str, list[LogEvent]] = {}
    unkeyed_events: list[LogEvent] = []

    for ev in events:
        key = _get_event_key(ev)
        if key:
            keyed_sessions.setdefault(key, []).append(ev)
        else:
            unkeyed_events.append(ev)

    # Phase 2: Time-cluster unkeyed events
    time_groups: list[list[LogEvent]] = []
    if unkeyed_events:
        current_group: list[LogEvent] = [unkeyed_events[0]]
        last_ts = _parse_ts(unkeyed_events[0].timestamp)

        for ev in unkeyed_events[1:]:
            ev_ts = _parse_ts(ev.timestamp)
            if ev_ts and last_ts:
                gap = abs((ev_ts - last_ts).total_seconds())
                if gap > SESSION_GAP_SEC:
                    time_groups.append(current_group)
                    current_group = []
            current_group.append(ev)
            if ev_ts:
                last_ts = ev_ts

        if current_group:
            time_groups.append(current_group)

    # Phase 3: Merge unkeyed events into keyed sessions if they overlap in time
    for group in time_groups:
        merged = False
        group_start = _parse_ts(group[0].timestamp)
        group_end = _parse_ts(group[-1].timestamp)

        if group_start and group_end:
            for key, keyed_evs in keyed_sessions.items():
                keyed_start = _parse_ts(keyed_evs[0].timestamp)
                keyed_end = _parse_ts(keyed_evs[-1].timestamp)
                if keyed_start and keyed_end:
                    # Check time overlap with buffer
                    buffer = timedelta(seconds=SESSION_GAP_SEC)
                    if (group_start <= keyed_end + buffer and
                            group_end >= keyed_start - buffer):
                        keyed_evs.extend(group)
                        merged = True
                        break

        if not merged:
            # Create new session for this time group
            sid = f"time:{uuid.uuid4().hex[:8]}"
            keyed_sessions[sid] = group

    # Phase 3.5: Merge keyed sessions that overlap in time
    # This handles cases where callId and roomName create separate groups
    # for events that belong to the same call.
    keyed_sessions = _merge_overlapping_keyed(keyed_sessions)

    # Phase 4: Build CallSession objects
    sessions: list[CallSession] = []
    for key, session_events in keyed_sessions.items():
        # Sort events by timestamp
        session_events.sort(key=lambda e: e.timestamp)

        # Extract identifiers
        call_id = None
        room_name = None
        for ev in session_events:
            if not call_id:
                call_id = ev.metadata.get("call_id")
            if not room_name:
                room_name = ev.metadata.get("room_name")

        sessions.append(CallSession(
            session_id=key,
            call_id=call_id,
            room_name=room_name,
            events=session_events,
            platform=platform,
        ))

    # Sort sessions by first event timestamp
    sessions.sort(key=lambda s: s.events[0].timestamp if s.events else "")

    # Post-merge: merge orphaned termination-only sessions into previous session
    sessions = _merge_orphaned_terminations(sessions)

    return sessions

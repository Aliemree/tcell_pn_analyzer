"""
Timeline Builder – constructs a human-readable, ordered call timeline
from a session's events with delta-time calculations.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from models.schemas import CallSession, EventType, LogEvent, TimelineEntry


# Human-readable descriptions for each event type
_EVENT_DESCRIPTIONS: dict[EventType, str] = {
    EventType.PN_RECEIVED: "Push notification received on device",
    EventType.PN_DISPLAYED: "Push notification displayed to user",
    EventType.VOIP_PN: "VoIP push notification (incoming call)",
    EventType.MISSED_CALL_PN: "Missed call push notification",
    EventType.APP_WAKE: "Application woke up / initialized",
    EventType.APP_LAUNCH: "Application launched",
    EventType.WAKE_LOCK: "Wake lock acquired",
    EventType.TOKEN_READY: "Authentication token is ready",
    EventType.TOKEN_MISSING: "⚠ Authentication token is missing",
    EventType.XMPP_CONNECTING: "XMPP connection attempt started",
    EventType.XMPP_CONNECTED: "XMPP connection established",
    EventType.XMPP_PING: "XMPP keepalive ping",
    EventType.XMPP_ERROR: "⚠ XMPP connection error",
    EventType.XMPP_TIMEOUT: "⚠ XMPP connection timeout",
    EventType.CALL_INITIATE: "Call initiated (handleInitiate)",
    EventType.CALL_INCOMING: "Incoming call state set",
    EventType.CALL_ACCEPT: "Call accepted by user",
    EventType.RINGING: "Ringing sent/received",
    EventType.ROOM_JOINED: "Joined conference room",
    EventType.CONFERENCE_WILL_JOIN: "Conference joining started",
    EventType.CONFERENCE_JOINED: "Conference/room joined successfully",
    EventType.OFFER_SENT: "SDP offer / P2P session created",
    EventType.ANSWER_RECEIVED: "SDP answer received",
    EventType.OFFER_RECEIVED: "ICE candidates received (P2P)",
    EventType.OFFER_ANSWERED: "Call offer answered locally",
    EventType.ICE_CHECKING: "ICE connectivity checking started",
    EventType.ICE_CONNECTED: "ICE connection established (P2P path found)",
    EventType.ICE_FAILED: "⚠ ICE connection failed",
    EventType.DTLS_SUCCESS: "DTLS handshake successful",
    EventType.DTLS_FAILED: "⚠ DTLS handshake failed",
    EventType.MEDIA_FLOWING: "Media is flowing (audio/video active)",
    EventType.MEDIA_ESTABLISHED: "Media established (bidirectional)",
    EventType.P2P_ESTABLISHED: "Peer-to-peer connection established",
    EventType.CALL_ACTIVE: "Call is active and established",
    EventType.CALL_TERMINATED: "Call terminated",
    EventType.CALL_FAILED: "⚠ Call failed",
    EventType.CALL_MISSED: "📞 Call missed (not answered)",
    EventType.CALL_ERROR: "⚠ Call error occurred",
    EventType.CALL_UNREACHABLE: "⚠ Callee unreachable",
    EventType.SETUP_TIME: "Setup timing measurement",
    EventType.NETWORK_INFO: "📶 Network state",
    EventType.GSM_ACTIVE: "⚠ GSM/cellular call detected (conflict)",
    EventType.TRANSPORT_EMPTY: "⚠ Transport empty – possible ICE/network issue",
    EventType.NETWORK_INFO: "Network type information",
}


def _parse_ts(ts: str) -> Optional[datetime]:
    """Best-effort timestamp parsing."""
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
    ts_clean = ts.strip()
    if len(ts_clean) > 5 and (ts_clean[-5] == '+' or ts_clean[-5] == '-') and ts_clean[-4:].isdigit():
        ts_clean = ts_clean[:-5].strip()
    # Normalize YYYY/MM/DD HH:mm:ss:SSS → YYYY-MM-DD HH:mm:ss.SSS
    if len(ts_clean) >= 23 and ts_clean[4] == '/' and ts_clean[7] == '/' and ts_clean[19] == ':':
        ts_clean = ts_clean[:10].replace('/', '-') + ' ' + ts_clean[11:19] + '.' + ts_clean[20:23]
    for fmt in formats:
        try:
            return datetime.strptime(ts_clean, fmt)
        except ValueError:
            continue
    return None


def build_timeline(session: CallSession) -> list[TimelineEntry]:
    """
    Build ordered timeline from session events.

    Deduplicates consecutive same-type events (e.g., multiple MEDIA_FLOWING)
    and calculates delta_ms from the first event.
    """
    if not session.events:
        return []

    # Sort by timestamp
    sorted_events = sorted(session.events, key=lambda e: e.timestamp)

    # Deduplicate consecutive same-type events (keep first and last)
    deduped: list[LogEvent] = []
    media_count = 0
    for ev in sorted_events:
        if ev.event_type == EventType.MEDIA_FLOWING:
            media_count += 1
            # Keep first and every 5th media event to show continuity
            if media_count == 1 or media_count % 5 == 0:
                deduped.append(ev)
        elif ev.event_type == EventType.XMPP_PING:
            # Keep only first XMPP ping
            if not any(e.event_type == EventType.XMPP_PING for e in deduped):
                deduped.append(ev)
        else:
            deduped.append(ev)

    # Build timeline entries with delta calculation
    first_ts = _parse_ts(deduped[0].timestamp)
    entries: list[TimelineEntry] = []

    for ev in deduped:
        ev_ts = _parse_ts(ev.timestamp)
        delta_ms = None
        if first_ts and ev_ts:
            delta_ms = int((ev_ts - first_ts).total_seconds() * 1000)

        # Build description with metadata
        desc = _EVENT_DESCRIPTIONS.get(ev.event_type, ev.event_type.value)

        # Enrich description with metadata
        if ev.event_type == EventType.CALL_TERMINATED:
            reason = ev.metadata.get("reason") or ev.metadata.get("end_reason")
            call_status = ev.metadata.get("call_status")
            duration = ev.metadata.get("duration_sec")
            if reason:
                desc += f" (reason: {reason})"
            elif call_status:
                desc += f" (status: {call_status})"
            if duration:
                desc += f" [duration: {duration}s]"
        elif ev.event_type == EventType.CALL_MISSED:
            reason = ev.metadata.get("reason")
            desc += f" (reason: {reason})" if reason else ""
        elif ev.event_type == EventType.CALL_INITIATE:
            call_type = ev.metadata.get("call_type", "")
            from_jid = ev.metadata.get("from_jid", "")
            to_jid = ev.metadata.get("to_jid", "")
            if call_type:
                desc += f" [{call_type}]"
            if from_jid:
                desc += f" from: {from_jid.split('@')[0]}"
            if to_jid:
                desc += f" to: {to_jid.split('@')[0]}"
        elif ev.event_type == EventType.CALL_ERROR:
            error_detail = ev.metadata.get("error_detail") or ev.metadata.get("reason", "")
            if error_detail:
                desc += f" ({error_detail})"
        elif ev.event_type in (EventType.ROOM_JOINED, EventType.CONFERENCE_JOINED):
            room = ev.metadata.get("room_name")
            if room:
                desc += f" ({room})"
        elif ev.event_type == EventType.SETUP_TIME:
            timing = ev.metadata.get("timing_type", "")
            value = ev.metadata.get("duration_value", "")
            unit = ev.metadata.get("duration_unit", "ms")
            if timing and value:
                desc = f"⏱ {timing}: {value} {unit}"
        elif ev.event_type == EventType.XMPP_CONNECTING:
            caller = ev.metadata.get("caller", "")
            if caller:
                desc += f" ({caller.strip()})"
        elif ev.event_type == EventType.NETWORK_INFO:
            net = ev.metadata.get("network_type", "")
            no_conn = ev.metadata.get("no_connectivity", "")
            conn_state = ev.metadata.get("connection_state", "")
            if no_conn == "true":
                desc = "📶 Connection lost (offline)"
            elif conn_state and "DISCONNECTED" in conn_state:
                desc = "📶 Connection lost (disconnected)"
            elif net:
                desc = f"📶 Network: {net}"
            else:
                desc = "📶 Network state changed"
        elif ev.event_type == EventType.MEDIA_FLOWING:
            bitrate = ev.metadata.get("bitrate")
            if bitrate:
                desc += f" [bitrate: {bitrate}]"

        entries.append(TimelineEntry(
            timestamp=ev.timestamp,
            event_type=ev.event_type,
            description=desc,
            delta_ms=delta_ms,
        ))

    return entries


def get_call_duration(session: CallSession) -> Optional[float]:
    """Extract call duration from session events (seconds)."""
    # Check for explicit duration_sec in event metadata
    for ev in reversed(session.events):
        dur = ev.metadata.get("duration_sec")
        if dur:
            return float(dur)

    # Calculate from MEDIA_ESTABLISHED / ICE_CONNECTED to CALL_TERMINATED
    media_start = None
    call_end = None
    for ev in session.events:
        if ev.event_type in (EventType.MEDIA_ESTABLISHED, EventType.P2P_ESTABLISHED,
                              EventType.ICE_CONNECTED, EventType.MEDIA_FLOWING,
                              EventType.CALL_ACTIVE):
            if media_start is None:
                media_start = _parse_ts(ev.timestamp)
        if ev.event_type in (EventType.CALL_TERMINATED, EventType.CALL_ERROR):
            call_end = _parse_ts(ev.timestamp)

    if media_start and call_end:
        return (call_end - media_start).total_seconds()

    # Fallback: CONFERENCE_JOINED to CALL_TERMINATED
    conf_start = None
    for ev in session.events:
        if ev.event_type in (EventType.CONFERENCE_JOINED, EventType.CONFERENCE_WILL_JOIN):
            if conf_start is None:
                conf_start = _parse_ts(ev.timestamp)
    if conf_start and call_end:
        return (call_end - conf_start).total_seconds()

    # No reliable duration — log may be incomplete (no CALL_TERMINATED)
    return None

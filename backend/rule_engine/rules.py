"""
Rule Engine – deterministic classification of call sessions.

Tuned for Turkcell BiP VoIP logs (Android + iOS).

HARD RULES:
- NO guessing. Only log-evidence-based classification.
- NO hallucinated events.
- Strict priority-ordered rule evaluation.

Classification priority (checked in order):
1. CALL_SUCCESS – media/P2P established + normal termination
2. NORMAL_USER_TERMINATION – call active, hangup by user
3. CALL_MISSED – explicit missed/no_answer
4. CALL_UNREACHABLE – explicit unreachable
5. PN_FAILURE – no push notification for incoming call
6. RACE_CONDITION – PN received but token missing
7. XMPP_FAILURE – XMPP connection failed/timeout
8. GSM_CONFLICT – GSM call active during VoIP call
9. ICE_FAILURE – ICE negotiation failed
10. DTLS_FAILURE – DTLS handshake failed
11. NETWORK_FAILURE – generic network issue
12. TIMEOUT_FAILURE – partial setup, stalled
13. UNKNOWN_FAILURE – catch-all
"""

from __future__ import annotations

from models.schemas import CallSession, Classification, EventType


def _has(events_set: set[EventType], *types: EventType) -> bool:
    """Check if ANY of the given event types exist."""
    return bool(events_set & set(types))


def _has_all(events_set: set[EventType], *types: EventType) -> bool:
    """Check if ALL of the given event types exist."""
    return set(types).issubset(events_set)


def _get_termination_reason(session: CallSession) -> str | None:
    """Extract termination reason from session events."""
    for ev in reversed(session.events):
        if ev.event_type in (EventType.CALL_TERMINATED, EventType.CALL_MISSED,
                              EventType.CALL_ERROR):
            reason = ev.metadata.get("reason") or ev.metadata.get("end_reason")
            if reason:
                return reason.lower()
            call_status = ev.metadata.get("call_status")
            if call_status:
                return call_status.lower()
    return None


def _get_call_state(session: CallSession) -> str | None:
    """Extract call state from CallAnalytics event."""
    for ev in reversed(session.events):
        cs = ev.metadata.get("call_state")
        if cs:
            return cs.lower()
    return None


def _get_duration(session: CallSession) -> float | None:
    """Extract call duration from SETUP_TIME events."""
    for ev in session.events:
        if ev.event_type == EventType.SETUP_TIME:
            tt = ev.metadata.get("timing_type", "")
            if "duration" in tt.lower():
                val = ev.metadata.get("duration_value")
                unit = ev.metadata.get("duration_unit", "ms")
                if val:
                    v = float(val)
                    if unit == "second":
                        return v
                    return v / 1000.0  # ms → sec
        dur = ev.metadata.get("duration_sec")
        if dur is not None:
            return float(dur)
    return None


def _media_established(events_set: set[EventType]) -> bool:
    """Check if media was established (any of the media indicators)."""
    return _has(events_set,
                EventType.MEDIA_ESTABLISHED,
                EventType.P2P_ESTABLISHED,
                EventType.MEDIA_FLOWING)


def classify(session: CallSession) -> tuple[Classification, str]:
    """
    Classify a call session into a deterministic result.

    Returns:
        (Classification, root_cause_description)
    """
    event_types: set[EventType] = {ev.event_type for ev in session.events}
    reason = _get_termination_reason(session)
    call_state = _get_call_state(session)
    duration = _get_duration(session)

    # ──────────────────────────────────────────────────────────
    # RULE 1: CALL_SUCCESS
    # Media/P2P established + call terminated normally
    # ──────────────────────────────────────────────────────────
    if _media_established(event_types):
        has_term = _has(event_types, EventType.CALL_TERMINATED)
        has_error = _has(event_types, EventType.CALL_ERROR)

        if has_term:
            # Media was established and call terminated.
            # Even if there's a CALL_ERROR, if duration > 0 the call was successful.
            if duration and duration > 0:
                return (
                    Classification.CALL_SUCCESS,
                    f"Call completed successfully. Media was established. "
                    f"Duration: {duration}s. "
                    f"Termination reason: {reason or 'normal'}."
                )
            if not has_error:
                return (
                    Classification.CALL_SUCCESS,
                    f"Call completed successfully. Media was established. "
                    f"Duration: {duration or 'N/A'}s. "
                    f"Termination reason: {reason or 'normal'}."
                )

        if has_error and not has_term:
            # Media was established but error without clean termination
            error_detail = ""
            for ev in session.events:
                if ev.event_type == EventType.CALL_ERROR:
                    error_detail = ev.metadata.get("error_detail", "") or ev.metadata.get("reason", "")
                    break
            return (
                Classification.NETWORK_FAILURE,
                f"Call was established (media flowing) but connection lost. "
                f"Error: {error_detail}. "
                f"Duration before error: {duration or 'N/A'}s."
            )

        if not has_term and not has_error:
            # Media established, no termination, no error — still in progress or success
            return (
                Classification.CALL_SUCCESS,
                f"Call media was established. Duration: {duration or 'N/A'}s."
            )

    # ──────────────────────────────────────────────────────────
    # RULE 2: NORMAL_USER_TERMINATION (iOS)
    # Hangup event from user
    # ──────────────────────────────────────────────────────────
    if _has(event_types, EventType.ICE_CONNECTED):
        if _has(event_types, EventType.CALL_TERMINATED):
            return (
                Classification.CALL_SUCCESS,
                f"Call completed successfully. ICE connected. "
                f"Duration: {duration or 'N/A'}s."
            )

    # ──────────────────────────────────────────────────────────
    # RULE 3: CALL_MISSED
    # Explicit missed/no_answer state
    # ──────────────────────────────────────────────────────────
    if _has(event_types, EventType.CALL_MISSED):
        return (
            Classification.CALL_MISSED_CLASSIFICATION,
            f"Incoming call was not answered (missed). "
            f"Reason: {reason or 'noAnswer'}. "
            f"The caller cancelled or timeout was reached."
        )

    if reason in ("no_answer", "noanswer", "missed"):
        return (
            Classification.CALL_MISSED_CLASSIFICATION,
            f"Call terminated with reason: {reason}. "
            f"The call was not answered by the user."
        )

    if call_state in ("noanswer", "missed"):
        return (
            Classification.CALL_MISSED_CLASSIFICATION,
            f"Call analytics reported state: {call_state}. "
            f"User did not answer the incoming call."
        )

    # ──────────────────────────────────────────────────────────
    # RULE 4: CALL_UNREACHABLE
    # Explicit unreachable state
    # ──────────────────────────────────────────────────────────
    if reason in ("unreachable",):
        return (
            Classification.CALL_UNREACHABLE_CLASSIFICATION,
            "Call terminated because the callee was unreachable. "
            "Device may have been offline or push notification not delivered."
        )

    if call_state in ("unreachable",):
        return (
            Classification.CALL_UNREACHABLE_CLASSIFICATION,
            "Call analytics reported unreachable state. "
            "The target device could not be reached."
        )

    # ──────────────────────────────────────────────────────────
    # RULE 5: PN_FAILURE
    # No push notification received for incoming call scenario
    # ──────────────────────────────────────────────────────────
    if not _has(event_types, EventType.PN_RECEIVED, EventType.VOIP_PN):
        if _has(event_types, EventType.MISSED_CALL_PN):
            return (
                Classification.PN_FAILURE,
                "Missed call notification received but original VoIP push "
                "was not delivered. Push notification delivery failure."
            )

    # ──────────────────────────────────────────────────────────
    # RULE 6: RACE_CONDITION
    # PN received but token was missing
    # ──────────────────────────────────────────────────────────
    if _has(event_types, EventType.PN_RECEIVED, EventType.VOIP_PN):
        if _has(event_types, EventType.TOKEN_MISSING):
            if not _has(event_types, EventType.TOKEN_READY):
                return (
                    Classification.RACE_CONDITION,
                    "Push notification received but authentication token "
                    "was not ready. Race condition between PN delivery and "
                    "token initialization."
                )

    # ──────────────────────────────────────────────────────────
    # RULE 7: XMPP_FAILURE
    # XMPP connection failed or timed out
    # ──────────────────────────────────────────────────────────
    if _has(event_types, EventType.XMPP_TIMEOUT):
        if not _has(event_types, EventType.XMPP_CONNECTED):
            return (
                Classification.XMPP_FAILURE,
                "XMPP connection timed out. Server was unreachable. "
                "DNS resolution or socket connection failed."
            )

    if _has(event_types, EventType.XMPP_ERROR):
        if not _has(event_types, EventType.XMPP_CONNECTED):
            return (
                Classification.XMPP_FAILURE,
                "XMPP signaling connection failed. "
                "Possible causes: network unavailable, server unreachable, "
                "or DNS resolution failure."
            )

    # ──────────────────────────────────────────────────────────
    # RULE 8: GSM_CONFLICT
    # GSM call active during VoIP attempt
    # ──────────────────────────────────────────────────────────
    if _has(event_types, EventType.GSM_ACTIVE):
        if not _media_established(event_types):
            return (
                Classification.GSM_CONFLICT,
                "A GSM/cellular call was active, preventing the VoIP "
                "call from establishing. Audio resources were unavailable."
            )

    # ──────────────────────────────────────────────────────────
    # RULE 9: ICE_FAILURE
    # ICE negotiation failed
    # ──────────────────────────────────────────────────────────
    if _has(event_types, EventType.ICE_FAILED):
        return (
            Classification.ICE_FAILURE,
            "ICE negotiation failed. Peer-to-peer connection could not "
            "be established. Possible causes: restrictive NAT, "
            "firewall blocking, or TURN server unavailable."
        )

    if _has(event_types, EventType.TRANSPORT_EMPTY):
        if not _media_established(event_types):
            return (
                Classification.ICE_FAILURE,
                "Transport was empty – ICE candidates could not establish "
                "a media path."
            )

    # ──────────────────────────────────────────────────────────
    # RULE 10: DTLS_FAILURE
    # ──────────────────────────────────────────────────────────
    if _has(event_types, EventType.DTLS_FAILED):
        if not _has(event_types, EventType.DTLS_SUCCESS):
            return (
                Classification.DTLS_FAILURE,
                "DTLS handshake failed. Secure media channel could not "
                "be established between peers."
            )

    # ──────────────────────────────────────────────────────────
    # RULE 11: NETWORK_FAILURE
    # XMPP connected then errored
    # ──────────────────────────────────────────────────────────
    if _has(event_types, EventType.XMPP_ERROR):
        if not _media_established(event_types):
            return (
                Classification.NETWORK_FAILURE,
                "XMPP connection was established but then failed. "
                "Signaling was disrupted before media could be established."
            )

    # ──────────────────────────────────────────────────────────
    # RULE 12: CALL_ERROR explicit
    # ──────────────────────────────────────────────────────────
    if _has(event_types, EventType.CALL_ERROR):
        error_detail = ""
        for ev in session.events:
            if ev.event_type == EventType.CALL_ERROR:
                error_detail = ev.metadata.get("error_detail", "") or ev.metadata.get("reason", "")
                break
        return (
            Classification.UNKNOWN_FAILURE,
            f"Call ended with error. Detail: {error_detail}."
        )

    # ──────────────────────────────────────────────────────────
    # RULE 13: Partial setup – timeout
    # ──────────────────────────────────────────────────────────
    if _has(event_types, EventType.CONFERENCE_JOINED, EventType.ROOM_JOINED):
        if not _media_established(event_types) and not _has(event_types, EventType.ICE_CONNECTED):
            return (
                Classification.TIMEOUT_FAILURE,
                "Conference/room joined but media never established. "
                "Possible offer/answer timeout or ICE negotiation stall."
            )

    if _has(event_types, EventType.CALL_INITIATE):
        if not _has(event_types, EventType.CONFERENCE_JOINED, EventType.ROOM_JOINED):
            if not _has(event_types, EventType.CALL_TERMINATED, EventType.CALL_MISSED):
                return (
                    Classification.TIMEOUT_FAILURE,
                    "Call was initiated but never joined conference. "
                    "Setup may have stalled or timed out."
                )

    # ──────────────────────────────────────────────────────────
    # FALLBACK: UNKNOWN
    # ──────────────────────────────────────────────────────────
    event_names = sorted(et.value for et in event_types)
    return (
        Classification.UNKNOWN_FAILURE,
        f"Could not determine root cause from available evidence. "
        f"Events found: {', '.join(event_names)}. "
        f"More log data may be needed for accurate classification."
    )

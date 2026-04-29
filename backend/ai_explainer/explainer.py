"""
AI Explainer – generates human-readable explanations from classification results.

This module does NOT use LLMs. It uses template-based generation from
deterministic rule engine output. AI is only for natural language explanation,
not for diagnosis.
"""

from __future__ import annotations

from models.schemas import (
    AnalysisResult,
    CallSession,
    Classification,
    EventType,
    TimelineEntry,
)


def _event_present(timeline: list[TimelineEntry], event_type: EventType) -> bool:
    return any(e.event_type == event_type for e in timeline)


def _count_events(timeline: list[TimelineEntry], event_type: EventType) -> int:
    return sum(1 for e in timeline if e.event_type == event_type)


def generate_explanation(result: AnalysisResult) -> str:
    """
    Generate a natural-language explanation of the analysis result.
    Based purely on deterministic classification + timeline evidence.
    """
    parts: list[str] = []
    timeline = result.timeline
    classification = result.classification

    # ── Push Notification phase ──
    if _event_present(timeline, EventType.PN_RECEIVED):
        parts.append("Push notification successfully reached the device.")
    elif classification == Classification.PN_FAILURE:
        parts.append(
            "Push notification was NOT received by the device. "
            "This is the root cause of the failure — the incoming call "
            "could not be delivered to the application."
        )

    # ── App Wake phase ──
    if _event_present(timeline, EventType.APP_WAKE):
        parts.append("The application woke up from background state.")

    # ── Token phase ──
    if _event_present(timeline, EventType.TOKEN_MISSING):
        parts.append(
            "WARNING: Authentication token was not available when needed. "
            "This indicates a race condition between push delivery and "
            "token initialization."
        )
    elif _event_present(timeline, EventType.TOKEN_READY):
        parts.append("Authentication token was ready.")

    # ── XMPP phase ──
    if _event_present(timeline, EventType.XMPP_CONNECTED):
        parts.append("XMPP signaling connection was established successfully.")
    elif _event_present(timeline, EventType.XMPP_ERROR):
        parts.append(
            "XMPP signaling connection failed. The device could not "
            "reach the signaling server."
        )

    # ── Room phase ──
    if _event_present(timeline, EventType.ROOM_JOINED):
        parts.append("Successfully joined the conference room.")

    # ── GSM conflict ──
    if _event_present(timeline, EventType.GSM_ACTIVE):
        parts.append(
            "A GSM/cellular call was detected as active, which conflicts "
            "with the VoIP call setup."
        )

    # ── ICE phase ──
    if _event_present(timeline, EventType.ICE_CONNECTED):
        parts.append("ICE negotiation succeeded — peer-to-peer path established.")
    elif _event_present(timeline, EventType.ICE_FAILED):
        parts.append(
            "ICE negotiation FAILED. No peer-to-peer media path could be "
            "established. This may be caused by restrictive NAT/firewall "
            "or TURN server issues."
        )

    # ── Transport empty ──
    if _event_present(timeline, EventType.TRANSPORT_EMPTY):
        parts.append(
            "Transport was reported as empty, indicating ICE candidates "
            "could not establish a media path."
        )

    # ── Media phase ──
    media_count = _count_events(timeline, EventType.MEDIA_FLOWING)
    if media_count > 0:
        parts.append(
            f"Media connection was successfully established "
            f"(detected {media_count} CONNECTION_STATS sample(s))."
        )

    # ── Call duration ──
    if result.call_duration_sec and result.call_duration_sec > 0:
        minutes = int(result.call_duration_sec // 60)
        seconds = int(result.call_duration_sec % 60)
        if minutes > 0:
            parts.append(f"Call duration: {minutes} minutes {seconds} seconds.")
        else:
            parts.append(f"Call duration: {seconds} seconds.")

    # ── Termination ──
    if _event_present(timeline, EventType.CALL_TERMINATED):
        # Find reason
        for entry in reversed(timeline):
            if entry.event_type == EventType.CALL_TERMINATED:
                if "other_party_left" in entry.description:
                    parts.append(
                        "Call ended normally when the other party left "
                        "the conversation."
                    )
                elif "normal" in entry.description or "user_hangup" in entry.description:
                    parts.append("Call ended normally.")
                else:
                    parts.append(f"Call terminated: {entry.description}")
                break

    # ── Final verdict ──
    verdict_map = {
        Classification.CALL_SUCCESS: (
            "VERDICT: Call completed successfully with no issues detected."
        ),
        Classification.NORMAL_USER_TERMINATION: (
            "VERDICT: Call was successful. Termination was initiated by "
            "the other party — this is normal behavior, NOT a failure."
        ),
        Classification.PN_FAILURE: (
            "VERDICT: FAILURE — Push notification never reached the device. "
            "Check PN infrastructure (FCM/APNs), device token registration, "
            "and server-side push delivery."
        ),
        Classification.RACE_CONDITION: (
            "VERDICT: FAILURE — Race condition detected. Push notification "
            "arrived before the app was ready with authentication tokens. "
            "Consider implementing token pre-caching or retry logic."
        ),
        Classification.NETWORK_FAILURE: (
            "VERDICT: FAILURE — Network/signaling failure. XMPP connection "
            "could not be established or was interrupted. Check network "
            "connectivity, XMPP server health, and firewall rules."
        ),
        Classification.GSM_CONFLICT: (
            "VERDICT: FAILURE — GSM call conflict. A cellular call was "
            "active and prevented VoIP call establishment. This is an "
            "expected platform limitation."
        ),
        Classification.ICE_FAILURE: (
            "VERDICT: FAILURE — ICE/media path failure. Signaling succeeded "
            "but peer-to-peer media connection could not be established. "
            "Check TURN/STUN server configuration, NAT type, and firewall rules."
        ),
        Classification.TIMEOUT_FAILURE: (
            "VERDICT: FAILURE — Setup timeout. Call setup started but never "
            "completed. Possible offer/answer timeout or ICE stall."
        ),
        Classification.UNKNOWN_FAILURE: (
            "VERDICT: UNDETERMINED — Could not determine exact root cause "
            "from available log data. Additional logs may be needed."
        ),
    }

    verdict = verdict_map.get(
        classification,
        "VERDICT: Analysis complete. See classification for details."
    )
    parts.append(verdict)

    return " ".join(parts)

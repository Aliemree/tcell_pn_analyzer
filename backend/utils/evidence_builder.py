"""
Evidence Builder — creates evidence lines from enriched events to support classifications.

Each classification must be backed by evidence. If no evidence exists,
the classification should be INSUFFICIENT_LOG_DATA.
"""

from __future__ import annotations

from models.schemas import (
    Classification,
    EnrichedEvent,
    EvidenceLine,
    EventType,
)


# Events that directly prove a classification (critical evidence)
_CRITICAL_EVIDENCE_MAP: dict[str, set[str]] = {
    "PN_FAILURE": {"MISSED_CALL_PN"},
    "CLIENT_CRASH": {"JS_CRASH"},
    "ICE_FAILURE": {"ICE_FAILED", "ICE_TIMEOUT"},
    "MEDIA_FAILURE": {"ICE_FAILED", "ICE_TIMEOUT", "JINGLE_TIMEOUT"},
    "XMPP_FAILURE": {"XMPP_ERROR", "XMPP_TIMEOUT"},
    "DTLS_FAILURE": {"DTLS_FAILED"},
    "GSM_CONFLICT": {"GSM_ACTIVE"},
    "RACE_CONDITION": {"TOKEN_MISSING"},
    "TOKEN_DELAY": {"TOKEN_MISSING", "TOKEN_READY"},
    "CALL_SUCCESS": {"MEDIA_ESTABLISHED", "P2P_ESTABLISHED", "MEDIA_FLOWING"},
    "NETWORK_FAILURE": {"XMPP_ERROR", "TRANSPORT_EMPTY"},
}

# Events that provide supporting context (high importance)
_HIGH_EVIDENCE: set[str] = {
    "PN_RECEIVED", "VOIP_PN", "VOIP_PN_IOS", "CALLKIT_INCOMING",
    "TOKEN_READY", "XMPP_CONNECTED", "ICE_CONNECTED",
    "CALL_TERMINATED", "CALL_MISSED", "RINGING",
}

# Severity mapping for event types
_SEVERITY_MAP: dict[str, str] = {
    "JS_CRASH": "critical",
    "ICE_FAILED": "error",
    "ICE_TIMEOUT": "error",
    "XMPP_ERROR": "error",
    "XMPP_TIMEOUT": "error",
    "DTLS_FAILED": "error",
    "JINGLE_TIMEOUT": "error",
    "TRANSPORT_EMPTY": "error",
    "CALL_FAILED": "error",
    "CALL_ERROR": "error",
    "TOKEN_MISSING": "warning",
    "CALL_MISSED": "warning",
    "GSM_ACTIVE": "warning",
    "ICE_CHECKING": "info",
    "XMPP_CONNECTING": "info",
}


def get_severity(event_type: str) -> str:
    """Get severity level for an event type."""
    return _SEVERITY_MAP.get(event_type, "info")


def build_evidence_lines(
    enriched_events: list[EnrichedEvent],
    classification: str,
) -> list[EvidenceLine]:
    """
    Build evidence lines from enriched events based on the classification.
    Returns evidence sorted by importance (critical first).
    """
    evidence: list[EvidenceLine] = []
    critical_types = _CRITICAL_EVIDENCE_MAP.get(classification, set())

    for evt in enriched_events:
        evt_type_str = evt.event_type.value if isinstance(evt.event_type, EventType) else str(evt.event_type)

        # Determine importance
        if evt_type_str in critical_types:
            importance = "critical"
        elif evt_type_str in _HIGH_EVIDENCE:
            importance = "high"
        elif evt.event_category in ("CRASH", "ICE"):
            importance = "medium"
        else:
            importance = "low"

        # Only include medium+ importance for output
        if importance == "low":
            continue

        evidence.append(EvidenceLine(
            event_id=evt.id,
            importance=importance,
            timestamp=evt.timestamp,
            event_type=evt_type_str,
            source_file=evt.source_file,
            line_number=evt.line_number,
            matched_pattern=evt.matched_pattern_name,
            explanation=_explain_evidence(evt_type_str, classification),
            raw_line_masked=evt.raw_line_masked,
            category=evt.event_category,
        ))

    # Sort: critical → high → medium
    importance_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    evidence.sort(key=lambda e: importance_order.get(e.importance, 3))

    return evidence


def _explain_evidence(event_type: str, classification: str) -> str:
    """Generate a brief explanation of why this event is evidence."""
    explanations: dict[str, str] = {
        "JS_CRASH": "JavaScript engine crash detected",
        "ICE_FAILED": "ICE connection failed",
        "ICE_TIMEOUT": "ICE connection timed out",
        "XMPP_ERROR": "XMPP connection error occurred",
        "XMPP_TIMEOUT": "XMPP connection timed out",
        "DTLS_FAILED": "DTLS handshake failed",
        "JINGLE_TIMEOUT": "Jingle IQ timeout (P2P signaling)",
        "TOKEN_MISSING": "Push notification token is missing",
        "TOKEN_READY": "Token is ready",
        "GSM_ACTIVE": "GSM call is active — conflicts with VoIP",
        "TRANSPORT_EMPTY": "Transport is empty — no network connection",
        "PN_RECEIVED": "Push notification reached the device",
        "VOIP_PN": "VoIP push notification received",
        "VOIP_PN_IOS": "iOS VoIP push notification received",
        "CALLKIT_INCOMING": "CallKit incoming call was reported",
        "XMPP_CONNECTED": "XMPP connection was established",
        "ICE_CONNECTED": "ICE connection was established",
        "MEDIA_ESTABLISHED": "Media flow started",
        "P2P_ESTABLISHED": "P2P connection was established",
        "MEDIA_FLOWING": "Media is flowing",
        "CALL_TERMINATED": "Call was terminated",
        "CALL_MISSED": "Call was missed",
        "MISSED_CALL_PN": "Missed-call notification — VoIP PN may not have arrived",
        "RINGING": "Ringing started",
    }
    return explanations.get(event_type, f"{event_type} detected")

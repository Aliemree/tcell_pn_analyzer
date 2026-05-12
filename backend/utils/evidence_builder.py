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
        "JS_CRASH": "JavaScript motor çökmesi tespit edildi",
        "ICE_FAILED": "ICE bağlantısı başarısız oldu",
        "ICE_TIMEOUT": "ICE bağlantı zaman aşımına uğradı",
        "XMPP_ERROR": "XMPP bağlantısında hata oluştu",
        "XMPP_TIMEOUT": "XMPP bağlantısı zaman aşımına uğradı",
        "DTLS_FAILED": "DTLS el sıkışması başarısız oldu",
        "JINGLE_TIMEOUT": "Jingle IQ zaman aşımı (P2P sinyalleşme)",
        "TOKEN_MISSING": "Push notification token'ı eksik",
        "TOKEN_READY": "Token hazır durumda",
        "GSM_ACTIVE": "GSM çağrısı aktif — VoIP ile çakışma",
        "TRANSPORT_EMPTY": "Transport boş — ağ bağlantısı yok",
        "PN_RECEIVED": "Push notification cihaza ulaştı",
        "VOIP_PN": "VoIP push notification alındı",
        "VOIP_PN_IOS": "iOS VoIP push notification alındı",
        "CALLKIT_INCOMING": "CallKit gelen çağrı bildirildi",
        "XMPP_CONNECTED": "XMPP bağlantısı kuruldu",
        "ICE_CONNECTED": "ICE bağlantısı kuruldu",
        "MEDIA_ESTABLISHED": "Medya akışı başladı",
        "P2P_ESTABLISHED": "P2P bağlantı kuruldu",
        "MEDIA_FLOWING": "Medya akıyor",
        "CALL_TERMINATED": "Çağrı sonlandırıldı",
        "CALL_MISSED": "Çağrı cevapsız kaldı",
        "MISSED_CALL_PN": "Cevapsız çağrı bildirimi — VoIP PN gelmemiş olabilir",
        "RINGING": "Çalma başladı",
    }
    return explanations.get(event_type, f"{event_type} tespit edildi")

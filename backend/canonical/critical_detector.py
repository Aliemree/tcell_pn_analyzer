"""
Critical Detector — identifies critical cases from sessions.

Assigns severity based on issue type and provides short summaries.
"""

from __future__ import annotations

from models.schemas import (
    CanonicalAnalysisState,
    CriticalCase,
    IceState,
    MediaState,
    PnState,
    TokenState,
    XmppState,
    CrashState,
    NetworkState,
    RelatedIdentifiers,
)


# Criteria: (code, description, severity)
_CRITICAL_CRITERIA: list[tuple[str, str, str]] = [
    ("PN_NOT_FOUND", "PN did not reach the device", "critical"),
    ("TOKEN_MISSING", "Push token is missing", "high"),
    ("TOKEN_DELAYED", "Token arrived late (>5s)", "medium"),
    ("XMPP_TIMEOUT", "XMPP connection timed out", "high"),
    ("ICE_FAILED", "ICE connection failed", "critical"),
    ("MEDIA_NOT_ESTABLISHED", "ICE OK but media was not established", "critical"),
    ("CRASH_DETECTED", "Application crash", "critical"),
    ("CALL_UNREACHABLE", "Call unreachable", "high"),
    ("NETWORK_FAILURE", "Network connection error", "high"),
]


def detect_critical_issues(
    state: CanonicalAnalysisState,
    classification: str,
    confidence: float = 0.0,
    timestamp: str | None = None,
    source_file: str | None = None,
    identifiers: RelatedIdentifiers | None = None,
    evidence_count: int = 0,
) -> CriticalCase | None:
    """
    Check if a session qualifies as a critical case.
    Returns CriticalCase if critical, None otherwise.
    """
    issue_codes: list[str] = []
    severity = "medium"
    summary_parts: list[str] = []

    # Check each criterion
    if state.pn_state == PnState.NOT_FOUND:
        issue_codes.append("PN_NOT_FOUND")
        summary_parts.append("PN not received")

    if state.token_state == TokenState.MISSING:
        issue_codes.append("TOKEN_MISSING")
        summary_parts.append("Token missing")

    if state.xmpp_state == XmppState.TIMEOUT:
        issue_codes.append("XMPP_TIMEOUT")
        summary_parts.append("XMPP timeout")

    if state.ice_state == IceState.FAILED:
        issue_codes.append("ICE_FAILED")
        summary_parts.append("ICE failed")

    if state.ice_state == IceState.CONNECTED and state.media_state == MediaState.NOT_ESTABLISHED:
        issue_codes.append("MEDIA_NOT_ESTABLISHED")
        summary_parts.append("ICE OK, media yok")

    if state.crash_state == CrashState.CRASH_DETECTED:
        issue_codes.append("CRASH_DETECTED")
        summary_parts.append("Crash detected")

    if state.network_state == NetworkState.SOCKET_FAILURE:
        issue_codes.append("NETWORK_FAILURE")
        summary_parts.append("Socket error")

    if classification in ("CALL_UNREACHABLE", "CALL_UNREACHABLE_CLASSIFICATION"):
        issue_codes.append("CALL_UNREACHABLE")
        summary_parts.append("Call unreachable")

    # Determine severity from highest
    if not issue_codes:
        # Not critical if classification is success or normal termination
        if classification in ("CALL_SUCCESS", "NORMAL_USER_TERMINATION"):
            return None
        # Any failure classification is at least medium
        if classification not in ("UNKNOWN_FAILURE",):
            issue_codes.append(classification)
            summary_parts.append(classification)
        else:
            return None

    # Assign highest severity from issues
    severity_order = {"critical": 3, "high": 2, "medium": 1}
    for code, _, sev in _CRITICAL_CRITERIA:
        if code in issue_codes:
            if severity_order.get(sev, 0) > severity_order.get(severity, 0):
                severity = sev

    short_summary = "; ".join(summary_parts) if summary_parts else classification

    return CriticalCase(
        classification=classification,
        severity=severity,
        confidence=confidence,
        timestamp=timestamp,
        source_file=source_file,
        identifiers=identifiers,
        short_summary=short_summary,
        evidence_count=evidence_count,
        issue_codes=issue_codes,
    )

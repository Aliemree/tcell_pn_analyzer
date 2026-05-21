"""
State Classifier — derives classification from CanonicalAnalysisState.

Priority-ordered rules: first matching rule wins, but all are checked
for secondary issues reporting.
"""

from __future__ import annotations

from models.schemas import (
    CanonicalAnalysisState,
    CrashState,
    IceState,
    MediaState,
    NetworkState,
    PnState,
    SignalingState,
    TerminationState,
    TokenState,
    XmppState,
)


class ClassificationResult:
    """Result of state-based classification."""

    def __init__(
        self,
        classification: str,
        severity: str,
        evidence_ids: list[str],
        explanation: str,
        secondary_issues: list[str] | None = None,
        why_not_other: dict[str, str] | None = None,
    ) -> None:
        self.classification = classification
        self.severity = severity  # critical, high, medium, low, info
        self.evidence_ids = evidence_ids
        self.explanation = explanation
        self.secondary_issues = secondary_issues or []
        self.why_not_other = why_not_other or {}


def classify_from_state(state: CanonicalAnalysisState) -> ClassificationResult:
    """
    Classify based on canonical state using priority-ordered rules.
    Returns classification with evidence and explanation.
    """
    secondary: list[str] = []
    why_not: dict[str, str] = {}

    # Collect all evidence IDs from the state
    all_evidence = []
    for ids in state.evidence_map.values():
        all_evidence.extend(ids)

    # ── Rule 1: CLIENT_CRASH (highest priority) ──────────────
    if state.crash_state == CrashState.CRASH_DETECTED:
        _check_secondary(state, secondary, exclude="CLIENT_CRASH")
        return ClassificationResult(
            classification="CLIENT_CRASH",
            severity="critical",
            evidence_ids=state.evidence_map.get("crash_state", []),
            explanation="A fatal crash was detected in the JavaScript engine. The WebRTC stack was terminated.",
            secondary_issues=secondary,
            why_not_other=why_not,
        )

    # ── Rule 2: PN_FAILURE ───────────────────────────────────
    if state.pn_state == PnState.NOT_FOUND:
        why_not["CLIENT_CRASH"] = "No crash was detected"
        return ClassificationResult(
            classification="PN_FAILURE",
            severity="critical",
            evidence_ids=state.evidence_map.get("pn_state", []),
            explanation="Push notification did not reach the device. The flow could not start because the call notification was not received.",
            secondary_issues=secondary,
            why_not_other=why_not,
        )

    # ── Rule 3: TOKEN_RACE_CONDITION ─────────────────────────
    if state.token_state == TokenState.MISSING:
        why_not["PN_FAILURE"] = "PN was received"
        why_not["CLIENT_CRASH"] = "No crash was detected"
        _check_secondary(state, secondary, exclude="RACE_CONDITION")
        return ClassificationResult(
            classification="RACE_CONDITION",
            severity="high",
            evidence_ids=state.evidence_map.get("token_state", []),
            explanation="PN was received but the push token was not ready. Token synchronization failed.",
            secondary_issues=secondary,
            why_not_other=why_not,
        )

    # ── Rule 4: TOKEN_DELAY ──────────────────────────────────
    if state.token_state == TokenState.DELAYED:
        why_not["RACE_CONDITION"] = "Token arrived later"
        _check_secondary(state, secondary, exclude="TOKEN_DELAY")
        return ClassificationResult(
            classification="TOKEN_DELAY",
            severity="medium",
            evidence_ids=state.evidence_map.get("token_state", []),
            explanation="The token was not ready when PN was received, but arrived later. The delay may have affected call setup.",
            secondary_issues=secondary,
            why_not_other=why_not,
        )

    # ── Rule 5: XMPP_FAILURE ────────────────────────────────
    if state.xmpp_state in (XmppState.DISCONNECTED, XmppState.TIMEOUT):
        why_not["TOKEN_DELAY"] = "No token issue, or it was resolved"
        _check_secondary(state, secondary, exclude="XMPP_FAILURE")
        return ClassificationResult(
            classification="XMPP_FAILURE",
            severity="high",
            evidence_ids=state.evidence_map.get("xmpp_state", []),
            explanation="XMPP connection could not be established or timed out. Signaling failed.",
            secondary_issues=secondary,
            why_not_other=why_not,
        )

    # ── Rule 6: GSM_CONFLICT ────────────────────────────────
    if state.network_state == NetworkState.CHANGED and "GSM_ACTIVE" in _types_from_evidence(state):
        why_not["XMPP_FAILURE"] = "XMPP connection was healthy"
        return ClassificationResult(
            classification="GSM_CONFLICT",
            severity="medium",
            evidence_ids=state.evidence_map.get("network_state", []),
            explanation="A VoIP call was attempted while a GSM call was active.",
            secondary_issues=secondary,
            why_not_other=why_not,
        )

    # ── Rule 7: ICE_FAILURE ──────────────────────────────────
    if state.ice_state == IceState.FAILED:
        _check_secondary(state, secondary, exclude="ICE_FAILURE")
        return ClassificationResult(
            classification="ICE_FAILURE",
            severity="high",
            evidence_ids=state.evidence_map.get("ice_state", []),
            explanation="ICE connection could not be established. The P2P media path could not be created.",
            secondary_issues=secondary,
            why_not_other=why_not,
        )

    # ── Rule 8: MEDIA_FAILURE ────────────────────────────────
    if state.media_state in (MediaState.FAILED, MediaState.NOT_ESTABLISHED):
        if state.ice_state == IceState.CONNECTED:
            _check_secondary(state, secondary, exclude="MEDIA_FAILURE")
            return ClassificationResult(
                classification="MEDIA_FAILURE",
                severity="high",
                evidence_ids=state.evidence_map.get("media_state", []),
                explanation="ICE connection was established, but media flow did not start.",
                secondary_issues=secondary,
                why_not_other=why_not,
            )

    # ── Rule 9: NETWORK_FAILURE ──────────────────────────────
    if state.network_state == NetworkState.SOCKET_FAILURE:
        return ClassificationResult(
            classification="NETWORK_FAILURE",
            severity="high",
            evidence_ids=state.evidence_map.get("network_state", []),
            explanation="The network connection dropped (transport empty). The call could not continue.",
            secondary_issues=secondary,
            why_not_other=why_not,
        )

    # ── Rule 10: CALL_MISSED ─────────────────────────────────
    if state.termination_state == TerminationState.MISSED:
        return ClassificationResult(
            classification="CALL_MISSED",
            severity="low",
            evidence_ids=state.evidence_map.get("termination_state", []),
            explanation="The call was not answered (missed call).",
            secondary_issues=secondary,
            why_not_other=why_not,
        )

    # ── Rule 11: CALL_UNREACHABLE ────────────────────────────
    if state.termination_state == TerminationState.UNREACHABLE:
        return ClassificationResult(
            classification="CALL_UNREACHABLE",
            severity="medium",
            evidence_ids=state.evidence_map.get("termination_state", []),
            explanation="The remote party is unreachable.",
            secondary_issues=secondary,
            why_not_other=why_not,
        )

    # ── Rule 12: TIMEOUT_FAILURE ─────────────────────────────
    if state.termination_state == TerminationState.TIMEOUT:
        _check_secondary(state, secondary, exclude="TIMEOUT_FAILURE")
        return ClassificationResult(
            classification="TIMEOUT_FAILURE",
            severity="medium",
            evidence_ids=state.evidence_map.get("termination_state", []),
            explanation="Call setup timed out.",
            secondary_issues=secondary,
            why_not_other=why_not,
        )

    # ── Rule 13: CALL_SUCCESS ────────────────────────────────
    if state.media_state == MediaState.ESTABLISHED:
        return ClassificationResult(
            classification="CALL_SUCCESS",
            severity="info",
            evidence_ids=state.evidence_map.get("media_state", []),
            explanation="The call was established successfully and media flowed.",
            secondary_issues=secondary,
            why_not_other=why_not,
        )

    # ── Rule 14: NORMAL_USER_TERMINATION ─────────────────────
    if state.ice_state == IceState.CONNECTED and state.termination_state in (
        TerminationState.USER_CANCEL, TerminationState.REMOTE_CANCEL
    ):
        return ClassificationResult(
            classification="NORMAL_USER_TERMINATION",
            severity="info",
            evidence_ids=all_evidence[:5],
            explanation="ICE connection was established and the call ended normally.",
            secondary_issues=secondary,
            why_not_other=why_not,
        )

    # ── Fallback: UNKNOWN_FAILURE ────────────────────────────
    _check_secondary(state, secondary, exclude="UNKNOWN_FAILURE")
    return ClassificationResult(
        classification="UNKNOWN_FAILURE",
        severity="medium",
        evidence_ids=all_evidence[:5],
        explanation="Insufficient evidence was found. A definitive classification could not be made.",
        secondary_issues=secondary,
        why_not_other=why_not,
    )


def _check_secondary(
    state: CanonicalAnalysisState,
    secondary: list[str],
    exclude: str,
) -> None:
    """Check for secondary issues from state (not the primary classification)."""
    if exclude != "TOKEN_DELAY" and state.token_state == TokenState.DELAYED:
        secondary.append("Token sync delay — token was not ready when PN arrived")
    if exclude != "XMPP_FAILURE" and state.xmpp_state in (XmppState.DISCONNECTED, XmppState.TIMEOUT):
        secondary.append("XMPP connection issue detected")
    if exclude != "ICE_FAILURE" and state.ice_state == IceState.FAILED:
        secondary.append("ICE connection failed")
    if exclude != "CLIENT_CRASH" and state.crash_state == CrashState.CRASH_DETECTED:
        secondary.append("JavaScript engine crash (Hermes/RCT)")
    if exclude != "NETWORK_FAILURE" and state.network_state == NetworkState.SOCKET_FAILURE:
        secondary.append("Network connection dropped (transport empty)")
    if exclude != "MEDIA_FAILURE" and state.media_state == MediaState.NOT_ESTABLISHED:
        secondary.append("Media flow could not be established")


def _types_from_evidence(state: CanonicalAnalysisState) -> set[str]:
    """Get all event type names from evidence map keys."""
    # This is a rough heuristic; in production we'd check actual events
    types: set[str] = set()
    if state.network_state == NetworkState.CHANGED:
        types.add("GSM_ACTIVE")
    return types

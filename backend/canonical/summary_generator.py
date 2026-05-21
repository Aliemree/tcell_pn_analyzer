"""
Summary Generator — produces user-friendly and technical summaries from canonical state.

Template-based (NO LLM). Deterministic output for same input.
"""

from __future__ import annotations

from canonical.state_classifier import ClassificationResult
from models.schemas import (
    CanonicalAnalysisState,
    CrashState,
    IceState,
    MediaState,
    PnState,
    TokenState,
    XmppState,
)


def generate_user_summary(
    state: CanonicalAnalysisState,
    result: ClassificationResult,
) -> str:
    """
    Generate user-friendly English summary.
    Format: "What happened? -> Where is the issue? -> What should be done?"
    """
    parts: list[str] = []

    # What happened?
    parts.append(f"[{result.classification}]")

    # PN state
    if state.pn_state == PnState.RECEIVED:
        parts.append("PN was received directly.")
    elif state.pn_state == PnState.INFERRED:
        parts.append("PN was inferred from downstream evidence.")
    elif state.pn_state == PnState.NOT_FOUND:
        parts.append("PN did not reach the device.")

    # Main explanation
    parts.append(result.explanation)

    # Secondary issues
    if result.secondary_issues:
        parts.append(f"Additional issues: {'; '.join(result.secondary_issues)}.")

    return " ".join(parts)


def generate_technical_summary(
    state: CanonicalAnalysisState,
    result: ClassificationResult,
) -> str:
    """
    Generate technical summary for engineers.
    Shows each phase state with evidence.
    """
    lines: list[str] = []
    lines.append(f"Classification: {result.classification} (severity: {result.severity})")
    lines.append(f"Platform: {state.platform}")
    lines.append("")
    lines.append("Phase States:")
    lines.append(f"  PN:          {state.pn_state.value}")
    lines.append(f"  UI:          {state.ui_state.value}")
    lines.append(f"  Token:       {state.token_state.value}")
    lines.append(f"  XMPP:        {state.xmpp_state.value}")
    lines.append(f"  Signaling:   {state.signaling_state.value}")
    lines.append(f"  ICE:         {state.ice_state.value}")
    lines.append(f"  Media:       {state.media_state.value}")
    lines.append(f"  Crash:       {state.crash_state.value}")
    lines.append(f"  Network:     {state.network_state.value}")
    lines.append(f"  Termination: {state.termination_state.value}")
    lines.append("")

    if state.missing_evidence:
        lines.append("Missing Evidence:")
        for m in state.missing_evidence:
            lines.append(f"  - {m}")
        lines.append("")

    if state.conflicting_evidence:
        lines.append("Conflicting Evidence:")
        for c in state.conflicting_evidence:
            lines.append(f"  - {c}")
        lines.append("")

    lines.append(f"Explanation: {result.explanation}")

    if result.secondary_issues:
        lines.append("")
        lines.append("Secondary Issues:")
        for s in result.secondary_issues:
            lines.append(f"  - {s}")

    return "\n".join(lines)


def generate_why_explanation(
    result: ClassificationResult,
    state: CanonicalAnalysisState,
) -> dict:
    """
    Generate "why this result" and "why not other results" explanation.
    """
    why_this = _build_why_this(result, state)
    why_not = result.why_not_other or {}

    # Fill in missing why_not explanations
    if "CALL_SUCCESS" not in why_not and result.classification != "CALL_SUCCESS":
        if state.media_state != MediaState.ESTABLISHED:
            why_not["CALL_SUCCESS"] = "Media flow was not established"
        else:
            why_not["CALL_SUCCESS"] = "Other issues were detected"

    if "PN_FAILURE" not in why_not and result.classification != "PN_FAILURE":
        if state.pn_state in (PnState.RECEIVED, PnState.INFERRED):
            why_not["PN_FAILURE"] = "PN receipt was proven"

    return {
        "why_this_result": why_this,
        "why_not_other_results": why_not,
    }


def _build_why_this(result: ClassificationResult, state: CanonicalAnalysisState) -> str:
    """Build explanation for why this classification was chosen."""
    reasons: dict[str, str] = {
        "CLIENT_CRASH": f"JS_CRASH event was detected. Crash state: {state.crash_state.value}",
        "PN_FAILURE": f"No PN event was found. PN state: {state.pn_state.value}",
        "RACE_CONDITION": f"Token was missing. Token state: {state.token_state.value}",
        "TOKEN_DELAY": f"Token arrived late. Token state: {state.token_state.value}",
        "XMPP_FAILURE": f"XMPP connection error. XMPP state: {state.xmpp_state.value}",
        "ICE_FAILURE": f"ICE connection failed. ICE state: {state.ice_state.value}",
        "MEDIA_FAILURE": f"Media was not established. Media state: {state.media_state.value}",
        "NETWORK_FAILURE": f"Network error. Network state: {state.network_state.value}",
        "CALL_SUCCESS": f"All phases succeeded. Media: {state.media_state.value}",
        "CALL_MISSED": "The call was not answered",
        "CALL_UNREACHABLE": "The remote party was unreachable",
        "TIMEOUT_FAILURE": "Call setup timed out",
        "GSM_CONFLICT": "VoIP call occurred while a GSM call was active",
    }
    return reasons.get(result.classification, result.explanation)

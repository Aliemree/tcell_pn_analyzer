"""
Confidence Calculator — computes 0-100 confidence score with breakdown.

Score components:
- Evidence (0-30): quantity and quality of evidence lines
- State Completeness (0-25): how many states are known vs UNKNOWN
- Consistency (0-20): no conflicts = full marks
- Pattern Match (0-15): average pattern confidence
- Context Coverage (0-10): event density and coverage
"""

from __future__ import annotations

from models.schemas import (
    CanonicalAnalysisState,
    ConfidenceBreakdown,
    ConsistencyResult,
    EvidenceLine,
    PnState,
    TokenState,
    XmppState,
    IceState,
    MediaState,
    CrashState,
    NetworkState,
    SignalingState,
    UiState,
    TerminationState,
)


def calculate_confidence(
    state: CanonicalAnalysisState,
    evidence_lines: list[EvidenceLine],
    consistency_result: ConsistencyResult,
    classification: str = "",
    total_events: int = 0,
) -> ConfidenceBreakdown:
    """
    Calculate confidence score from evidence, state completeness, and consistency.
    Returns detailed breakdown.
    """
    limiting: list[str] = []

    # ── Evidence Score (0-30) ──
    ev_count = len(evidence_lines)
    critical_count = sum(1 for e in evidence_lines if e.importance == "critical")
    if ev_count == 0:
        evidence_score = 0.0
        limiting.append("No evidence lines found")
    elif ev_count <= 2:
        evidence_score = 10.0
        limiting.append("Very few evidence lines (<=2)")
    elif ev_count <= 5:
        evidence_score = 20.0
    else:
        evidence_score = 30.0
    # Bonus for critical evidence
    if critical_count > 0:
        evidence_score = min(30.0, evidence_score + 5.0)

    # ── State Completeness (0-25) ──
    states = [
        state.pn_state != PnState.UNKNOWN,
        state.ui_state != UiState.UNKNOWN,
        state.token_state != TokenState.UNKNOWN,
        state.xmpp_state != XmppState.UNKNOWN,
        state.signaling_state != SignalingState.UNKNOWN,
        state.ice_state != IceState.UNKNOWN,
        state.media_state != MediaState.UNKNOWN,
        state.crash_state != CrashState.UNKNOWN,
        state.network_state != NetworkState.UNKNOWN,
        state.termination_state != TerminationState.UNKNOWN,
    ]
    known_count = sum(states)
    state_score = (known_count / 10.0) * 25.0
    if known_count <= 3:
        limiting.append(f"Only {known_count}/10 state fields are known")

    # ── Consistency Score (0-20) ──
    if consistency_result.is_consistent:
        consistency_score = 20.0
    elif consistency_result.auto_corrected_fields:
        consistency_score = 10.0
        limiting.append("Consistency check applied a correction")
    else:
        consistency_score = 0.0
        limiting.append("Unresolved consistency conflict exists")

    # ── Pattern Match Score (0-15) ──
    # Based on total events matched — more events = higher confidence
    if total_events >= 10:
        pattern_score = 15.0
    elif total_events >= 5:
        pattern_score = 10.0
    elif total_events >= 2:
        pattern_score = 5.0
    else:
        pattern_score = 0.0
        limiting.append("Very few events detected")

    # ── Context Coverage (0-10) ──
    # If we have both start and end of call lifecycle
    has_pn = state.pn_state not in (PnState.UNKNOWN, PnState.NOT_FOUND)
    has_termination = state.termination_state != TerminationState.UNKNOWN
    has_media = state.media_state != MediaState.UNKNOWN
    coverage_points = sum([has_pn, has_termination, has_media, total_events >= 5])
    context_score = min(10.0, (coverage_points / 4.0) * 10.0)

    # ── Total ──
    total = evidence_score + state_score + consistency_score + pattern_score + context_score

    # ── Apply Caps ──
    if ev_count == 0:
        total = min(total, 50.0)
    if not consistency_result.is_consistent and not consistency_result.auto_corrected_fields:
        total = min(total, 60.0)
    if total_events < 3:
        total = min(total, 40.0)
    if known_count == 0:
        total = min(total, 20.0)
    if classification == "UNKNOWN_FAILURE":
        total = min(total, 65.0)
    if state.pn_state == PnState.INFERRED:
        total = min(total, 75.0)

    # ── Explanation ──
    if total >= 80:
        explanation = (
            f"This result is supported with high confidence. "
            f"There are {ev_count} evidence lines, {known_count}/10 known states, and a consistent analysis."
        )
    elif total >= 50:
        explanation = (
            f"This result is supported with medium confidence. "
            f"There are {ev_count} evidence lines, but some gaps limit certainty."
        )
    else:
        explanation = (
            f"This result has low confidence. "
            f"Evidence is insufficient or state information is missing. Validation with additional logs is recommended."
        )

    if limiting:
        explanation += " Limiting factors: " + "; ".join(limiting) + "."

    return ConfidenceBreakdown(
        total_score=round(total, 1),
        evidence_score=round(evidence_score, 1),
        state_completeness_score=round(state_score, 1),
        consistency_score=round(consistency_score, 1),
        pattern_match_score=round(pattern_score, 1),
        context_coverage_score=round(context_score, 1),
        explanation=explanation,
        limiting_factors=limiting,
    )

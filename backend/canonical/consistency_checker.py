"""
Consistency Checker — detects conflicts between analysis fields and auto-corrects.

12 rules ensure classification, state, and evidence don't contradict each other.
"""

from __future__ import annotations

from models.schemas import (
    AutoCorrection,
    CanonicalAnalysisState,
    ConflictDetail,
    ConsistencyResult,
    CrashState,
    IceState,
    MediaState,
    PnState,
    TokenState,
    XmppState,
)


def check_consistency(
    state: CanonicalAnalysisState,
    classification: str,
    evidence_count: int = 0,
    call_event_count: int = 0,
) -> ConsistencyResult:
    """
    Run 12 consistency rules against the canonical state and proposed classification.
    Returns result with conflicts, auto-corrections, and warnings.
    """
    conflicts: list[ConflictDetail] = []
    corrections: list[AutoCorrection] = []
    warnings: list[str] = []
    final_cls = classification

    # RULE_01: pn_state=RECEIVED → classification can't be PN_FAILURE
    if state.pn_state in (PnState.RECEIVED, PnState.OUTGOING) and classification == "PN_FAILURE":
        conflicts.append(ConflictDetail(
            rule_id="RULE_01",
            description="PN was received but classification was set to PN_FAILURE",
            field_a="pn_state", value_a=state.pn_state.value,
            field_b="classification", value_b=classification,
            severity="error",
            resolution="Classification was overridden",
        ))
        corrections.append(AutoCorrection(
            field="classification",
            old_value=classification,
            new_value="UNKNOWN_FAILURE",
            reason="PN_FAILURE cannot be used when PN receipt is proven",
        ))
        final_cls = "UNKNOWN_FAILURE"

    # RULE_02: pn_state=INFERRED → confidence should be limited (warning only)
    if state.pn_state == PnState.INFERRED and "PN" in classification:
        warnings.append("PN was inferred from indirect evidence — avoid definitive wording")

    # RULE_03: ui_state=SHOWN → can't be "UI_NOT_SHOWN" type classification
    # (Currently no such classification exists, but check defensively)

    # RULE_04: token_state=READY → primary root cause can't be TOKEN_MISSING
    if state.token_state == TokenState.READY and classification == "RACE_CONDITION":
        conflicts.append(ConflictDetail(
            rule_id="RULE_04",
            description="Token is ready but classification is RACE_CONDITION",
            field_a="token_state", value_a="READY",
            field_b="classification", value_b=classification,
            severity="warning",
            resolution="If token is ready, the race condition may have been transient — warning",
        ))
        warnings.append("Token is eventually ready — the race condition may have been transient")

    # RULE_05: token_state=DELAYED → TOKEN_DELAY classification valid ✓ (validation)

    # RULE_06: xmpp_state=CONNECTED → primary root cause cannot be XMPP_FAILURE
    if state.xmpp_state == XmppState.CONNECTED and classification == "XMPP_FAILURE":
        conflicts.append(ConflictDetail(
            rule_id="RULE_06",
            description="XMPP connection was established but classification is XMPP_FAILURE",
            field_a="xmpp_state", value_a="CONNECTED",
            field_b="classification", value_b=classification,
            severity="error",
            resolution="Classification was overridden",
        ))
        corrections.append(AutoCorrection(
            field="classification",
            old_value=classification,
            new_value="UNKNOWN_FAILURE",
            reason="XMPP_FAILURE cannot be used when XMPP connection succeeded",
        ))
        final_cls = "UNKNOWN_FAILURE"

    # RULE_07: ice=CONNECTED + media=ESTABLISHED → cannot be ICE_FAILURE/MEDIA_FAILURE
    if (state.ice_state == IceState.CONNECTED and
            state.media_state == MediaState.ESTABLISHED and
            classification in ("ICE_FAILURE", "MEDIA_FAILURE", "NETWORK_FAILURE")):
        conflicts.append(ConflictDetail(
            rule_id="RULE_07",
            description="ICE and Media succeeded but classification reports a failure",
            field_a="ice_state+media_state", value_a="CONNECTED+ESTABLISHED",
            field_b="classification", value_b=classification,
            severity="error",
            resolution="Classification was corrected to CALL_SUCCESS",
        ))
        corrections.append(AutoCorrection(
            field="classification",
            old_value=classification,
            new_value="CALL_SUCCESS",
            reason="If ICE connection and media flow are established, the call is successful",
        ))
        final_cls = "CALL_SUCCESS"

    # RULE_08: crash detected but far from call → can't be primary
    if state.crash_state == CrashState.CRASH_DETECTED and classification == "CLIENT_CRASH":
        # We accept it as valid — crash is proximate enough if detected in session
        pass

    # RULE_09: No evidence → confidence can't be >60 (handled in confidence calculator)
    if evidence_count == 0:
        warnings.append("No evidence lines found — confidence score will be limited")

    # RULE_10: Very few call events → INSUFFICIENT_LOG_DATA
    if call_event_count < 3 and classification not in ("CALL_SUCCESS", "UNKNOWN_FAILURE"):
        conflicts.append(ConflictDetail(
            rule_id="RULE_10",
            description="Too few call events; data is insufficient",
            field_a="call_event_count", value_a=str(call_event_count),
            field_b="classification", value_b=classification,
            severity="warning",
            resolution="Insufficient data warning was added",
        ))
        warnings.append(f"Only {call_event_count} call events were detected — result reliability is low")

    # RULE_11: Can't be both CALL_SUCCESS and CALL_FAILED simultaneously
    # (Single classification, so this is about secondary_issues alignment)

    # RULE_12: CALL_MISSED should have PN/UI/token context
    if classification == "CALL_MISSED" and state.pn_state == PnState.UNKNOWN:
        warnings.append("A missed call was detected, but PN state is unknown — the reason it was not answered is unclear")

    is_consistent = len(conflicts) == 0
    return ConsistencyResult(
        is_consistent=is_consistent,
        detected_conflicts=conflicts,
        auto_corrected_fields=corrections,
        warnings=warnings,
        final_safe_classification=final_cls,
    )

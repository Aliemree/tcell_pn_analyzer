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
            description="PN alındı ancak classification PN_FAILURE olarak verilmiş",
            field_a="pn_state", value_a=state.pn_state.value,
            field_b="classification", value_b=classification,
            severity="error",
            resolution="Classification override edildi",
        ))
        corrections.append(AutoCorrection(
            field="classification",
            old_value=classification,
            new_value="UNKNOWN_FAILURE",
            reason="PN alındığı kanıtlandığı halde PN_FAILURE verilemez",
        ))
        final_cls = "UNKNOWN_FAILURE"

    # RULE_02: pn_state=INFERRED → confidence should be limited (warning only)
    if state.pn_state == PnState.INFERRED and "PN" in classification:
        warnings.append("PN dolaylı kanıtla çıkarıldı — kesin ifade kullanılmamalı")

    # RULE_03: ui_state=SHOWN → can't be "UI_NOT_SHOWN" type classification
    # (Currently no such classification exists, but check defensively)

    # RULE_04: token_state=READY → primary root cause can't be TOKEN_MISSING
    if state.token_state == TokenState.READY and classification == "RACE_CONDITION":
        conflicts.append(ConflictDetail(
            rule_id="RULE_04",
            description="Token hazır ancak classification RACE_CONDITION",
            field_a="token_state", value_a="READY",
            field_b="classification", value_b=classification,
            severity="warning",
            resolution="Token hazır olmasına rağmen race condition varsa geçici eksiklik olabilir — uyarı",
        ))
        warnings.append("Token nihayetinde hazır durumda — race condition geçici olmuş olabilir")

    # RULE_05: token_state=DELAYED → TOKEN_DELAY classification valid ✓ (validation)

    # RULE_06: xmpp_state=CONNECTED → primary root cause XMPP_FAILURE olamaz
    if state.xmpp_state == XmppState.CONNECTED and classification == "XMPP_FAILURE":
        conflicts.append(ConflictDetail(
            rule_id="RULE_06",
            description="XMPP bağlantı kurulmuş ancak classification XMPP_FAILURE",
            field_a="xmpp_state", value_a="CONNECTED",
            field_b="classification", value_b=classification,
            severity="error",
            resolution="Classification override edildi",
        ))
        corrections.append(AutoCorrection(
            field="classification",
            old_value=classification,
            new_value="UNKNOWN_FAILURE",
            reason="XMPP bağlantısı başarılıysa XMPP_FAILURE olamaz",
        ))
        final_cls = "UNKNOWN_FAILURE"

    # RULE_07: ice=CONNECTED + media=ESTABLISHED → ICE_FAILURE/MEDIA_FAILURE olamaz
    if (state.ice_state == IceState.CONNECTED and
            state.media_state == MediaState.ESTABLISHED and
            classification in ("ICE_FAILURE", "MEDIA_FAILURE", "NETWORK_FAILURE")):
        conflicts.append(ConflictDetail(
            rule_id="RULE_07",
            description="ICE ve Media başarılı ancak classification hata bildiriyor",
            field_a="ice_state+media_state", value_a="CONNECTED+ESTABLISHED",
            field_b="classification", value_b=classification,
            severity="error",
            resolution="Classification CALL_SUCCESS olarak düzeltildi",
        ))
        corrections.append(AutoCorrection(
            field="classification",
            old_value=classification,
            new_value="CALL_SUCCESS",
            reason="ICE bağlantısı ve media akışı kurulmuşsa çağrı başarılı",
        ))
        final_cls = "CALL_SUCCESS"

    # RULE_08: crash detected but far from call → can't be primary
    if state.crash_state == CrashState.CRASH_DETECTED and classification == "CLIENT_CRASH":
        # We accept it as valid — crash is proximate enough if detected in session
        pass

    # RULE_09: No evidence → confidence can't be >60 (handled in confidence calculator)
    if evidence_count == 0:
        warnings.append("Kanıt satırı bulunamadı — güven skoru sınırlı olacak")

    # RULE_10: Very few call events → INSUFFICIENT_LOG_DATA
    if call_event_count < 3 and classification not in ("CALL_SUCCESS", "UNKNOWN_FAILURE"):
        conflicts.append(ConflictDetail(
            rule_id="RULE_10",
            description="Çok az çağrı event'i var, yeterli veri yok",
            field_a="call_event_count", value_a=str(call_event_count),
            field_b="classification", value_b=classification,
            severity="warning",
            resolution="Yetersiz veri uyarısı eklendi",
        ))
        warnings.append(f"Sadece {call_event_count} çağrı event'i tespit edildi — sonuç güvenilirliği düşük")

    # RULE_11: Can't be both CALL_SUCCESS and CALL_FAILED simultaneously
    # (Single classification, so this is about secondary_issues alignment)

    # RULE_12: CALL_MISSED should have PN/UI/token context
    if classification == "CALL_MISSED" and state.pn_state == PnState.UNKNOWN:
        warnings.append("Cevapsız çağrı tespit edildi ancak PN durumu bilinmiyor — neden cevaplanmadığı belirsiz")

    is_consistent = len(conflicts) == 0
    return ConsistencyResult(
        is_consistent=is_consistent,
        detected_conflicts=conflicts,
        auto_corrected_fields=corrections,
        warnings=warnings,
        final_safe_classification=final_cls,
    )

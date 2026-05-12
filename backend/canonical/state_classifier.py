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
            explanation="JavaScript motorunda ölümcül bir çökme tespit edildi. WebRTC yığını sonlandırıldı.",
            secondary_issues=secondary,
            why_not_other=why_not,
        )

    # ── Rule 2: PN_FAILURE ───────────────────────────────────
    if state.pn_state == PnState.NOT_FOUND:
        why_not["CLIENT_CRASH"] = "Crash tespit edilmedi"
        return ClassificationResult(
            classification="PN_FAILURE",
            severity="critical",
            evidence_ids=state.evidence_map.get("pn_state", []),
            explanation="Push notification cihaza ulaşmadı. Çağrı bildirimi alınamadığı için akış başlayamadı.",
            secondary_issues=secondary,
            why_not_other=why_not,
        )

    # ── Rule 3: TOKEN_RACE_CONDITION ─────────────────────────
    if state.token_state == TokenState.MISSING:
        why_not["PN_FAILURE"] = "PN alındı"
        why_not["CLIENT_CRASH"] = "Crash tespit edilmedi"
        _check_secondary(state, secondary, exclude="RACE_CONDITION")
        return ClassificationResult(
            classification="RACE_CONDITION",
            severity="high",
            evidence_ids=state.evidence_map.get("token_state", []),
            explanation="PN alındı ancak push token hazır değildi. Token senkronizasyon hatası.",
            secondary_issues=secondary,
            why_not_other=why_not,
        )

    # ── Rule 4: TOKEN_DELAY ──────────────────────────────────
    if state.token_state == TokenState.DELAYED:
        why_not["RACE_CONDITION"] = "Token sonra alındı"
        _check_secondary(state, secondary, exclude="TOKEN_DELAY")
        return ClassificationResult(
            classification="TOKEN_DELAY",
            severity="medium",
            evidence_ids=state.evidence_map.get("token_state", []),
            explanation="PN alındığında token hazır değildi, sonra alındı. Gecikme çağrı kurulumunu etkilemiş olabilir.",
            secondary_issues=secondary,
            why_not_other=why_not,
        )

    # ── Rule 5: XMPP_FAILURE ────────────────────────────────
    if state.xmpp_state in (XmppState.DISCONNECTED, XmppState.TIMEOUT):
        why_not["TOKEN_DELAY"] = "Token sorunu yok veya çözüldü"
        _check_secondary(state, secondary, exclude="XMPP_FAILURE")
        return ClassificationResult(
            classification="XMPP_FAILURE",
            severity="high",
            evidence_ids=state.evidence_map.get("xmpp_state", []),
            explanation="XMPP bağlantısı kurulamadı veya zaman aşımına uğradı. Sinyalleşme başarısız.",
            secondary_issues=secondary,
            why_not_other=why_not,
        )

    # ── Rule 6: GSM_CONFLICT ────────────────────────────────
    if state.network_state == NetworkState.CHANGED and "GSM_ACTIVE" in _types_from_evidence(state):
        why_not["XMPP_FAILURE"] = "XMPP bağlantısı sorunsuz"
        return ClassificationResult(
            classification="GSM_CONFLICT",
            severity="medium",
            evidence_ids=state.evidence_map.get("network_state", []),
            explanation="GSM çağrısı aktifken VoIP çağrısı yapılmaya çalışıldı.",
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
            explanation="ICE bağlantısı kurulamadı. P2P medya yolu oluşturulamadı.",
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
                explanation="ICE bağlantısı kuruldu ancak medya akışı başlamadı.",
                secondary_issues=secondary,
                why_not_other=why_not,
            )

    # ── Rule 9: NETWORK_FAILURE ──────────────────────────────
    if state.network_state == NetworkState.SOCKET_FAILURE:
        return ClassificationResult(
            classification="NETWORK_FAILURE",
            severity="high",
            evidence_ids=state.evidence_map.get("network_state", []),
            explanation="Ağ bağlantısı koptu (transport empty). Çağrı sürdürülemedi.",
            secondary_issues=secondary,
            why_not_other=why_not,
        )

    # ── Rule 10: CALL_MISSED ─────────────────────────────────
    if state.termination_state == TerminationState.MISSED:
        return ClassificationResult(
            classification="CALL_MISSED",
            severity="low",
            evidence_ids=state.evidence_map.get("termination_state", []),
            explanation="Çağrı cevaplanmadı (cevapsız çağrı).",
            secondary_issues=secondary,
            why_not_other=why_not,
        )

    # ── Rule 11: CALL_UNREACHABLE ────────────────────────────
    if state.termination_state == TerminationState.UNREACHABLE:
        return ClassificationResult(
            classification="CALL_UNREACHABLE",
            severity="medium",
            evidence_ids=state.evidence_map.get("termination_state", []),
            explanation="Karşı taraf ulaşılabilir değil.",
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
            explanation="Çağrı kurulumu zaman aşımına uğradı.",
            secondary_issues=secondary,
            why_not_other=why_not,
        )

    # ── Rule 13: CALL_SUCCESS ────────────────────────────────
    if state.media_state == MediaState.ESTABLISHED:
        return ClassificationResult(
            classification="CALL_SUCCESS",
            severity="info",
            evidence_ids=state.evidence_map.get("media_state", []),
            explanation="Çağrı başarıyla kuruldu ve medya aktı.",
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
            explanation="ICE bağlantısı kuruldu ve çağrı normal şekilde sonlandırıldı.",
            secondary_issues=secondary,
            why_not_other=why_not,
        )

    # ── Fallback: UNKNOWN_FAILURE ────────────────────────────
    _check_secondary(state, secondary, exclude="UNKNOWN_FAILURE")
    return ClassificationResult(
        classification="UNKNOWN_FAILURE",
        severity="medium",
        evidence_ids=all_evidence[:5],
        explanation="Yeterli kanıt bulunamadı. Kesin sınıflandırma yapılamadı.",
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
        secondary.append("Token senkronizasyon gecikmesi — PN geldiğinde token hazır değildi")
    if exclude != "XMPP_FAILURE" and state.xmpp_state in (XmppState.DISCONNECTED, XmppState.TIMEOUT):
        secondary.append("XMPP bağlantı sorunu tespit edildi")
    if exclude != "ICE_FAILURE" and state.ice_state == IceState.FAILED:
        secondary.append("ICE bağlantısı başarısız oldu")
    if exclude != "CLIENT_CRASH" and state.crash_state == CrashState.CRASH_DETECTED:
        secondary.append("JavaScript motor çökmesi (Hermes/RCT)")
    if exclude != "NETWORK_FAILURE" and state.network_state == NetworkState.SOCKET_FAILURE:
        secondary.append("Ağ bağlantısı koptu (transport empty)")
    if exclude != "MEDIA_FAILURE" and state.media_state == MediaState.NOT_ESTABLISHED:
        secondary.append("Medya akışı kurulamadı")


def _types_from_evidence(state: CanonicalAnalysisState) -> set[str]:
    """Get all event type names from evidence map keys."""
    # This is a rough heuristic; in production we'd check actual events
    types: set[str] = set()
    if state.network_state == NetworkState.CHANGED:
        types.add("GSM_ACTIVE")
    return types

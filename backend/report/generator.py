"""
Report Generator — orchestrates executive, technical, and evidence reports.

Generates Markdown, JSON, and CSV formats.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from models.schemas import (
    AnalysisResult,
    CanonicalAnalysisState,
    ConfidenceBreakdown,
    ConsistencyResult,
    EvidenceLine,
    ActionItem,
)


def generate_executive_summary(
    result: AnalysisResult,
    confidence: Optional[ConfidenceBreakdown] = None,
    actions: Optional[list[ActionItem]] = None,
) -> str:
    """Generate a non-technical executive summary in Markdown."""
    lines: list[str] = []
    lines.append("# Çağrı Analiz Özeti")
    lines.append("")
    lines.append(f"**Tarih:** {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append(f"**Platform:** {result.platform}")
    if result.call_id:
        lines.append(f"**Call ID:** `{result.call_id[:12]}...`")
    lines.append("")

    # Classification
    lines.append("## Sonuç")
    lines.append("")
    cls_display = result.classification.value.replace("_", " ").title()
    lines.append(f"**Durum:** {cls_display}")
    lines.append("")

    # Root cause
    lines.append("## Kök Neden")
    lines.append("")
    lines.append(result.root_cause or "Belirlenemedi")
    lines.append("")

    # Confidence
    if confidence:
        lines.append(f"**Güven Skoru:** {confidence.total_score}/100")
        lines.append("")

    # Impact
    lines.append("## Kullanıcı Etkisi")
    lines.append("")
    impact = _get_user_impact(result.classification.value)
    lines.append(impact)
    lines.append("")

    # Actions
    if actions:
        lines.append("## Önerilen Aksiyonlar")
        lines.append("")
        for i, action in enumerate(actions[:3], 1):
            lines.append(f"{i}. **{action.action_title}** ({action.who_should_check})")
            lines.append(f"   - {action.concrete_next_step}")
        lines.append("")

    return "\n".join(lines)


def generate_technical_report(
    result: AnalysisResult,
    state: Optional[CanonicalAnalysisState] = None,
    evidence_lines: Optional[list[EvidenceLine]] = None,
    confidence: Optional[ConfidenceBreakdown] = None,
    consistency: Optional[ConsistencyResult] = None,
) -> str:
    """Generate a detailed technical report in Markdown."""
    lines: list[str] = []
    lines.append("# Teknik Analiz Raporu")
    lines.append("")
    lines.append(f"**Oluşturulma:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"**Platform:** {result.platform}")
    lines.append(f"**Event Sayısı:** {result.event_count}")
    if result.call_duration_sec:
        lines.append(f"**Çağrı Süresi:** {result.call_duration_sec:.1f}s")
    lines.append("")

    # Identifiers
    lines.append("## Tanımlayıcılar")
    lines.append("")
    if result.call_id:
        lines.append(f"- **Call ID:** `{result.call_id}`")
    if result.room_name:
        lines.append(f"- **Room Name:** `{result.room_name}`")
    lines.append("")

    # Classification
    lines.append("## Sınıflandırma")
    lines.append("")
    lines.append(f"- **Classification:** {result.classification.value}")
    lines.append(f"- **Root Cause:** {result.root_cause}")
    if result.secondary_issues:
        lines.append(f"- **İkincil Sorunlar:** {', '.join(result.secondary_issues)}")
    lines.append("")

    # State Summary
    if state:
        lines.append("## State Özeti")
        lines.append("")
        lines.append(f"| Alan | Durum |")
        lines.append(f"|------|-------|")
        lines.append(f"| PN | {state.pn_state.value} |")
        lines.append(f"| Token | {state.token_state.value} |")
        lines.append(f"| XMPP | {state.xmpp_state.value} |")
        lines.append(f"| Signaling | {state.signaling_state.value} |")
        lines.append(f"| ICE | {state.ice_state.value} |")
        lines.append(f"| Media | {state.media_state.value} |")
        lines.append(f"| Crash | {state.crash_state.value} |")
        lines.append(f"| Network | {state.network_state.value} |")
        lines.append(f"| Termination | {state.termination_state.value} |")
        lines.append("")

    # Confidence
    if confidence:
        lines.append("## Güven Analizi")
        lines.append("")
        lines.append(f"- **Toplam:** {confidence.total_score}/100")
        lines.append(f"- **Kanıt:** {confidence.evidence_score}/30")
        lines.append(f"- **State Completeness:** {confidence.state_completeness_score}/25")
        lines.append(f"- **Tutarlılık:** {confidence.consistency_score}/20")
        lines.append(f"- **Pattern Match:** {confidence.pattern_match_score}/15")
        lines.append(f"- **Context Coverage:** {confidence.context_coverage_score}/10")
        if confidence.limiting_factors:
            lines.append(f"- **Kısıtlayıcılar:** {'; '.join(confidence.limiting_factors)}")
        lines.append("")

    # Consistency
    if consistency and not consistency.is_consistent:
        lines.append("## Tutarlılık Uyarıları")
        lines.append("")
        for c in consistency.detected_conflicts:
            lines.append(f"- ⚠️ [{c.rule_id}] {c.description}")
        for w in consistency.warnings:
            lines.append(f"- ℹ️ {w}")
        lines.append("")

    # Evidence
    if evidence_lines:
        lines.append("## Kanıt Satırları")
        lines.append("")
        lines.append("| # | Zaman | Olay | Önem | Açıklama |")
        lines.append("|---|-------|------|------|----------|")
        for i, ev in enumerate(evidence_lines[:20], 1):
            lines.append(f"| {i} | {ev.timestamp} | {ev.event_type} | {ev.importance} | {ev.explanation} |")
        lines.append("")

    # Timeline
    if result.timeline:
        lines.append("## Timeline")
        lines.append("")
        for entry in result.timeline[:30]:
            delta = f"+{entry.delta_ms}ms" if entry.delta_ms is not None else ""
            lines.append(f"- `{entry.timestamp}` {delta} — {entry.event_type.value}: {entry.description}")
        lines.append("")

    return "\n".join(lines)


def generate_evidence_csv(evidence_lines: list[EvidenceLine]) -> str:
    """Generate evidence as CSV string."""
    import csv
    import io
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["timestamp", "event_type", "importance", "category", "source_file",
                     "line_number", "explanation", "raw_line_masked"])
    for ev in evidence_lines:
        writer.writerow([
            ev.timestamp, ev.event_type, ev.importance, ev.category,
            ev.source_file or "", ev.line_number or "", ev.explanation,
            ev.raw_line_masked or "",
        ])
    return output.getvalue()


def generate_evidence_json(evidence_lines: list[EvidenceLine]) -> list[dict]:
    """Generate evidence as JSON-serializable list."""
    return [ev.model_dump() for ev in evidence_lines]


def _get_user_impact(classification: str) -> str:
    """Get user-friendly impact description."""
    impacts = {
        "PN_FAILURE": "Kullanıcı gelen çağrı bildirimini hiç almadı. Çağrıyı cevaplamak mümkün olmadı.",
        "RACE_CONDITION": "Bildirim geldi ancak uygulama zamanında başlayamadı. Çağrı kaçırıldı.",
        "TOKEN_DELAY": "Çağrı başlatma gecikti. Kullanıcı kısa bir süre bekledi veya çağrı düştü.",
        "XMPP_FAILURE": "Çağrı sinyali iletilemedi. Kullanıcı çağrıyı hiç görmedi veya bağlanamadı.",
        "ICE_FAILURE": "Bağlantı kurulamadı. Kullanıcı çağrıya bağlandığını düşünse de ses gelmedi.",
        "MEDIA_FAILURE": "Bağlantı kuruldu ancak ses iletimi başarısız. Sessiz çağrı yaşandı.",
        "NETWORK_FAILURE": "Ağ problemi nedeniyle çağrı düştü veya kurulamadı.",
        "CLIENT_CRASH": "Uygulama çöktü. Çağrı aniden kesildi.",
        "GSM_CONFLICT": "GSM çağrısı VoIP çağrısını kesti. Kullanıcı iki çağrı arasında kaldı.",
        "CALL_SUCCESS": "Çağrı başarıyla tamamlandı. Kullanıcı herhangi bir sorun yaşamadı.",
        "CALL_MISSED": "Çağrı cevapsız kaldı.",
    }
    return impacts.get(classification, "Çağrı tamamlanamadı. Kök neden analizi gerekli.")

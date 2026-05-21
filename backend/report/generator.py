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
    lines.append("# Call Analysis Summary")
    lines.append("")
    lines.append(f"**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append(f"**Platform:** {result.platform}")
    if result.call_id:
        lines.append(f"**Call ID:** `{result.call_id[:12]}...`")
    lines.append("")

    # Classification
    lines.append("## Result")
    lines.append("")
    cls_display = result.classification.value.replace("_", " ").title()
    lines.append(f"**Status:** {cls_display}")
    lines.append("")

    # Root cause
    lines.append("## Root Cause")
    lines.append("")
    lines.append(result.root_cause or "Not determined")
    lines.append("")

    # Confidence
    if confidence:
        lines.append(f"**Confidence Score:** {confidence.total_score}/100")
        lines.append("")

    # Impact
    lines.append("## User Impact")
    lines.append("")
    impact = _get_user_impact(result.classification.value)
    lines.append(impact)
    lines.append("")

    # Actions
    if actions:
        lines.append("## Recommended Actions")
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
    lines.append("# Technical Analysis Report")
    lines.append("")
    lines.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"**Platform:** {result.platform}")
    lines.append(f"**Event Count:** {result.event_count}")
    lines.append("")

    # Identifiers
    lines.append("## Identifiers")
    lines.append("")
    if result.call_id:
        lines.append(f"- **Call ID:** `{result.call_id}`")
    if result.room_name:
        lines.append(f"- **Room Name:** `{result.room_name}`")
    lines.append("")

    # Classification
    lines.append("## Classification")
    lines.append("")
    lines.append(f"- **Classification:** {result.classification.value}")
    lines.append(f"- **Root Cause:** {result.root_cause}")
    if result.secondary_issues:
        lines.append(f"- **Secondary Issues:** {', '.join(result.secondary_issues)}")
    lines.append("")

    # State Summary
    if state:
        lines.append("## State Summary")
        lines.append("")
        lines.append(f"| Field | State |")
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
        lines.append("## Confidence Analysis")
        lines.append("")
        lines.append(f"- **Total:** {confidence.total_score}/100")
        lines.append(f"- **Evidence:** {confidence.evidence_score}/30")
        lines.append(f"- **State Completeness:** {confidence.state_completeness_score}/25")
        lines.append(f"- **Consistency:** {confidence.consistency_score}/20")
        lines.append(f"- **Pattern Match:** {confidence.pattern_match_score}/15")
        lines.append(f"- **Context Coverage:** {confidence.context_coverage_score}/10")
        if confidence.limiting_factors:
            lines.append(f"- **Limiting Factors:** {'; '.join(confidence.limiting_factors)}")
        lines.append("")

    # Consistency
    if consistency and not consistency.is_consistent:
        lines.append("## Consistency Warnings")
        lines.append("")
        for c in consistency.detected_conflicts:
            lines.append(f"- ⚠️ [{c.rule_id}] {c.description}")
        for w in consistency.warnings:
            lines.append(f"- ℹ️ {w}")
        lines.append("")

    # Evidence
    if evidence_lines:
        lines.append("## Evidence Lines")
        lines.append("")
        lines.append("| # | Time | Event | Importance | Explanation |")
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
        "PN_FAILURE": "The user never received the incoming-call notification, so the call could not be answered.",
        "RACE_CONDITION": "The notification arrived, but the app could not start in time and the call was missed.",
        "TOKEN_DELAY": "Call setup was delayed. The user waited briefly or the call dropped.",
        "XMPP_FAILURE": "Call signaling could not be delivered. The user did not see or could not join the call.",
        "ICE_FAILURE": "The connection could not be established. The user may have joined but heard no audio.",
        "MEDIA_FAILURE": "The connection was established, but media transmission failed, causing a silent call.",
        "NETWORK_FAILURE": "A network problem caused the call to drop or prevented setup.",
        "CLIENT_CRASH": "The app crashed and the call was interrupted unexpectedly.",
        "GSM_CONFLICT": "A GSM call interrupted the VoIP call, leaving the user between two calls.",
        "CALL_SUCCESS": "The call completed successfully. The user did not experience an issue.",
        "CALL_MISSED": "The call was not answered.",
    }
    return impacts.get(classification, "The call did not complete. Root-cause analysis is required.")

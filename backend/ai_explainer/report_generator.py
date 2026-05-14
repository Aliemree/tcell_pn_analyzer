"""
Structured Report Generator – produces the strict text output format
matching the VoIP analysis specification.

Generates per-session reports with:
- Call Analysis summary
- Timeline with correct T+Xms deltas
- Root Cause description
- Short summary
"""

from __future__ import annotations

from models.schemas import AnalysisResult, EventType, TimelineEntry


def _delta_str(ms: int | None) -> str:
    """Format delta_ms into readable T+X notation."""
    if ms is None:
        return "T+???ms"
    if ms == 0:
        return "T+0ms"
    if ms < 1000:
        return f"T+{ms}ms"
    if ms < 60000:
        sec = ms / 1000
        return f"T+{sec:.0f}ms" if sec == int(sec) else f"T+{int(ms)}ms"
    minutes = ms // 60000
    secs = (ms % 60000) // 1000
    return f"T+{minutes}m{secs}s"


def _status_field(timeline: list[TimelineEntry], yes_type: EventType, no_type: EventType | None = None) -> str:
    types = {e.event_type for e in timeline}
    if yes_type in types:
        return "✅ Success"
    if no_type and no_type in types:
        return "❌ Failed"
    return "— Not detected"


def _pn_status(timeline: list[TimelineEntry]) -> str:
    types = {e.event_type for e in timeline}
    pn_events = {EventType.VOIP_PN, EventType.VOIP_PN_IOS, EventType.CALLKIT_INCOMING,
                 EventType.PN_RECEIVED, EventType.MISSED_CALL_PN}
    # If no PN events exist but a CALL_INITIATE does, it's an outgoing call
    if not (types & pn_events) and EventType.CALL_INITIATE in types:
        return "N/A (Outgoing Call)"
    if EventType.VOIP_PN in types:
        return "VoIP PN Received"
    if EventType.VOIP_PN_IOS in types or EventType.CALLKIT_INCOMING in types:
        return "VoIP PN Received"
    if EventType.PN_RECEIVED in types:
        return "Received"
    if EventType.MISSED_CALL_PN in types:
        return "Missed Call PN Only"
    return "Not Received"


def _token_status(timeline: list[TimelineEntry]) -> str:
    types = {e.event_type for e in timeline}
    if EventType.TOKEN_MISSING in types:
        return "Missing"
    if EventType.TOKEN_READY in types:
        return "Ready"
    return "Unknown"


def _xmpp_status(timeline: list[TimelineEntry]) -> str:
    types = {e.event_type for e in timeline}
    if EventType.XMPP_CONNECTED in types:
        return "Connected"
    if EventType.XMPP_TIMEOUT in types:
        return "Timeout"
    if EventType.XMPP_ERROR in types:
        return "Failed"
    if EventType.XMPP_CONNECTING in types:
        return "Connecting..."
    return "Unknown"


def _ice_status(timeline: list[TimelineEntry]) -> str:
    types = {e.event_type for e in timeline}
    if EventType.P2P_ESTABLISHED in types or EventType.MEDIA_ESTABLISHED in types:
        return "P2P Established"
    if EventType.ICE_CONNECTED in types:
        return "Connected"
    if EventType.ICE_FAILED in types:
        return "Failed"
    if EventType.ICE_CHECKING in types:
        return "Checking..."
    return "N/A"


def _final_state(result: AnalysisResult) -> str:
    cls = result.classification
    cls_val = cls.value if hasattr(cls, 'value') else cls
    if cls_val in ("CALL_SUCCESS", "NORMAL_USER_TERMINATION"):
        return "Completed"
    if cls_val == "CALL_MISSED":
        return "Missed"
    if cls_val == "CALL_UNREACHABLE":
        return "Unreachable"
    if "FAILURE" in cls_val or cls_val == "RACE_CONDITION" or cls_val == "GSM_CONFLICT":
        return "Failed"
    return "Unknown"


def generate_structured_report(result: AnalysisResult) -> str:
    """Generate the strict text-format analysis report."""
    lines: list[str] = []

    # ── Header ──
    lines.append("### 📞 Call Analysis")
    lines.append("")
    lines.append(f"- **Call ID:** {result.call_id or 'N/A'}")
    if result.room_name:
        lines.append(f"- **Room Name:** {result.room_name}")

    # Time range from first to last timeline event
    if result.timeline:
        t_start = result.timeline[0].timestamp
        t_end = result.timeline[-1].timestamp
        result.time_range = f"{t_start} → {t_end}"
        lines.append(f"- **Time Range:** {t_start} → {t_end}")
    else:
        lines.append("- **Time Range:** N/A")

    pn = _pn_status(result.timeline)
    token = _token_status(result.timeline)
    xmpp = _xmpp_status(result.timeline)
    ice = _ice_status(result.timeline)
    final = _final_state(result)

    # Only set status fields if they are not already populated by canonical state
    if not result.pn_status or result.pn_status == "UNKNOWN":
        result.pn_status = pn
    if not result.token_status or result.token_status == "UNKNOWN":
        result.token_status = token
    if not result.xmpp_status or result.xmpp_status == "UNKNOWN":
        result.xmpp_status = xmpp
    if not result.ice_status or result.ice_status == "UNKNOWN":
        result.ice_status = ice
    if not result.final_state or result.final_state == "UNKNOWN":
        result.final_state = final

    lines.append(f"- **PN Status:** {result.pn_status}")
    lines.append(f"- **Token Status:** {result.token_status}")
    lines.append(f"- **XMPP Status:** {result.xmpp_status}")
    lines.append(f"- **ICE Status:** {result.ice_status}")
    lines.append(f"- **Final State:** {result.final_state}")
    lines.append(f"- **Classification:** {result.classification.value if hasattr(result.classification, 'value') else result.classification}")
    if result.call_duration_sec:
        lines.append(f"- **Duration:** {result.call_duration_sec:.1f}s")
    lines.append("")

    # ── Timeline ──
    lines.append("---")
    lines.append("")
    lines.append("### ⏱️ Timeline")
    lines.append("")

    # Validate: check if all deltas are 0 (the CRITICAL RULE)
    all_zero = all(
        (e.delta_ms is None or e.delta_ms == 0)
        for e in result.timeline
    )
    if all_zero and len(result.timeline) > 1:
        lines.append("> ⚠️ WARNING: All events resolved to T+0ms. ")
        lines.append("> Timestamps may be identical or unparseable.")
        lines.append("")

    for entry in result.timeline:
        delta = _delta_str(entry.delta_ms)
        lines.append(f"{delta:<12} → {entry.description}")

    lines.append("")

    # ── Root Cause ──
    lines.append("---")
    lines.append("")
    lines.append("### 🔍 Root Cause")
    lines.append("")
    lines.append(result.root_cause)
    lines.append("")

    # ── Summary ──
    lines.append("---")
    lines.append("")
    lines.append("### 📌 Summary")
    lines.append("")

    # Generate concise 1-2 sentence summary
    summary = _make_short_summary(result, pn, token, xmpp, ice, final)
    lines.append(summary)
    lines.append("")

    return "\n".join(lines)


def _make_short_summary(
    result: AnalysisResult,
    pn: str, token: str, xmpp: str, ice: str, final: str
) -> str:
    """Generate 1-2 sentence summary."""
    cls = result.classification

    if cls == "CALL_SUCCESS":
        dur = f" ({result.call_duration_sec:.0f}s)" if result.call_duration_sec else ""
        return f"Call completed successfully{dur}. All VoIP stages passed without issues."

    if cls == "NORMAL_USER_TERMINATION":
        dur = f" lasting {result.call_duration_sec:.0f}s" if result.call_duration_sec else ""
        return f"Call was established{dur} and ended normally when the other party disconnected. No failure detected."

    if cls == "PN_FAILURE":
        return "Push notification never reached the device. The incoming call could not be delivered to the application."

    if cls == "RACE_CONDITION":
        return f"Push notification received but authentication token was {token.lower()}, causing a race condition that prevented signaling."

    if cls == "NETWORK_FAILURE":
        return f"XMPP signaling connection failed ({xmpp}). Network connectivity or server availability issue."

    if cls == "GSM_CONFLICT":
        return "A GSM/cellular call was active and blocked the VoIP call from establishing."

    if cls == "ICE_FAILURE":
        return f"Signaling completed but ICE negotiation failed ({ice}). No peer-to-peer media path could be established."

    if cls == "TIMEOUT_FAILURE":
        return "Call setup initiated but timed out before media could be established."

    return f"Analysis inconclusive. Classification: {cls}. Additional log data may be needed."

"""
State Builder — derives CanonicalAnalysisState from enriched events.

Each VoIP phase state is determined by examining event evidence.
Logic follows BiP-specific patterns: PN → Token → XMPP → Signaling → ICE → Media.
"""

from __future__ import annotations

from models.schemas import (
    CanonicalAnalysisState,
    CrashState,
    EnrichedEvent,
    EventType,
    IceState,
    MediaState,
    NetworkState,
    PnState,
    SignalingState,
    TerminationState,
    TokenState,
    UiState,
    XmppState,
)
from utils.identifier_extractor import RelatedIdentifiers


def build_canonical_state(
    enriched_events: list[EnrichedEvent],
    platform: str = "unknown",
    identifiers: RelatedIdentifiers | None = None,
) -> CanonicalAnalysisState:
    """
    Build canonical analysis state from enriched events.
    Each state field is derived from event evidence with tracking.
    """
    state = CanonicalAnalysisState(platform=platform)
    if identifiers:
        state.identifiers = identifiers

    # Build lookup sets
    types: set[str] = set()
    for evt in enriched_events:
        t = evt.event_type.value if isinstance(evt.event_type, EventType) else str(evt.event_type)
        types.add(t)

    # Build evidence map as we go
    evidence_map: dict[str, list[str]] = {}

    def _record(field: str, evt_ids: list[str]) -> None:
        evidence_map.setdefault(field, []).extend(evt_ids)

    # Event IDs by type
    ids_by_type: dict[str, list[str]] = {}
    for evt in enriched_events:
        t = evt.event_type.value if isinstance(evt.event_type, EventType) else str(evt.event_type)
        ids_by_type.setdefault(t, []).append(evt.id)

    # ── PN State ─────────────────────────────────────────────
    pn_types = {"PN_RECEIVED", "VOIP_PN", "VOIP_PN_IOS", "CALLKIT_INCOMING"}
    pn_found = pn_types & types
    if pn_found:
        state.pn_state = PnState.RECEIVED
        for pt in pn_found:
            _record("pn_state", ids_by_type.get(pt, []))
    else:
        # Inference: downstream events imply PN was received
        downstream = {"XMPP_CONNECTED", "ICE_CHECKING", "RINGING", "CONFERENCE_JOINED",
                      "CALL_ACCEPT", "MEDIA_ESTABLISHED"}
        downstream_found = downstream & types
        if len(downstream_found) >= 2:
            state.pn_state = PnState.INFERRED
            for dt in downstream_found:
                _record("pn_state", ids_by_type.get(dt, []))
        elif "CALL_INITIATE" in types:
            # No PN but CALL_INITIATE present → outgoing call
            state.pn_state = PnState.OUTGOING
            _record("pn_state", ids_by_type.get("CALL_INITIATE", []))
        elif "MISSED_CALL_PN" in types:
            state.pn_state = PnState.NOT_FOUND
            _record("pn_state", ids_by_type.get("MISSED_CALL_PN", []))
        else:
            state.pn_state = PnState.NOT_FOUND
            state.missing_evidence.append("pn_state: No PN event found")

    # ── UI State ─────────────────────────────────────────────
    ui_types = {"CALLKIT_INCOMING", "CALL_INCOMING", "RINGING"}
    ui_found = ui_types & types
    if ui_found:
        state.ui_state = UiState.SHOWN
        for ut in ui_found:
            _record("ui_state", ids_by_type.get(ut, []))
    elif state.pn_state in (PnState.RECEIVED, PnState.INFERRED):
        state.ui_state = UiState.NOT_SHOWN
        state.missing_evidence.append("ui_state: PN received but no UI event")
    else:
        state.ui_state = UiState.UNKNOWN

    # ── Token State ──────────────────────────────────────────
    has_ready = "TOKEN_READY" in types
    has_missing = "TOKEN_MISSING" in types

    if has_ready and has_missing:
        # Token was missing initially, then became ready → still READY (delay is normal)
        state.token_state = TokenState.READY
        _record("token_state", ids_by_type.get("TOKEN_MISSING", []))
        _record("token_state", ids_by_type.get("TOKEN_READY", []))
    elif has_ready:
        state.token_state = TokenState.READY
        _record("token_state", ids_by_type.get("TOKEN_READY", []))
    elif has_missing:
        state.token_state = TokenState.MISSING
        _record("token_state", ids_by_type.get("TOKEN_MISSING", []))
    else:
        state.token_state = TokenState.UNKNOWN

    # ── XMPP State ───────────────────────────────────────────
    has_connected = "XMPP_CONNECTED" in types
    has_error = "XMPP_ERROR" in types
    has_timeout = "XMPP_TIMEOUT" in types
    has_connecting = "XMPP_CONNECTING" in types

    if has_connected and has_error:
        # Error followed by reconnect → RECONNECTING (normal BiP behavior)
        state.xmpp_state = XmppState.RECONNECTING
        _record("xmpp_state", ids_by_type.get("XMPP_CONNECTED", []))
        _record("xmpp_state", ids_by_type.get("XMPP_ERROR", []))
        state.conflicting_evidence.append("xmpp_state: Both CONNECTED and ERROR seen")
    elif has_connected:
        state.xmpp_state = XmppState.CONNECTED
        _record("xmpp_state", ids_by_type.get("XMPP_CONNECTED", []))
    elif has_timeout:
        state.xmpp_state = XmppState.TIMEOUT
        _record("xmpp_state", ids_by_type.get("XMPP_TIMEOUT", []))
    elif has_error:
        state.xmpp_state = XmppState.DISCONNECTED
        _record("xmpp_state", ids_by_type.get("XMPP_ERROR", []))
    elif has_connecting:
        state.xmpp_state = XmppState.UNKNOWN
        _record("xmpp_state", ids_by_type.get("XMPP_CONNECTING", []))
    else:
        state.xmpp_state = XmppState.UNKNOWN

    # ── Signaling State ──────────────────────────────────────
    if "RINGING" in types:
        state.signaling_state = SignalingState.RINGING_SENT
        _record("signaling_state", ids_by_type.get("RINGING", []))
    elif "CALL_INITIATE" in types or "OFFER_SENT" in types or "OFFER_RECEIVED" in types:
        state.signaling_state = SignalingState.STARTED
        for st in ("CALL_INITIATE", "OFFER_SENT", "OFFER_RECEIVED"):
            if st in types:
                _record("signaling_state", ids_by_type.get(st, []))
    elif "CALL_INCOMING" in types:
        state.signaling_state = SignalingState.INITIATE_RECEIVED
        _record("signaling_state", ids_by_type.get("CALL_INCOMING", []))
    elif "CALL_UNREACHABLE" in types:
        state.signaling_state = SignalingState.FAILED
        _record("signaling_state", ids_by_type.get("CALL_UNREACHABLE", []))
    else:
        state.signaling_state = SignalingState.UNKNOWN

    # ── ICE State ────────────────────────────────────────────
    if "ICE_CONNECTED" in types:
        state.ice_state = IceState.CONNECTED
        _record("ice_state", ids_by_type.get("ICE_CONNECTED", []))
    elif "ICE_FAILED" in types or "ICE_TIMEOUT" in types:
        state.ice_state = IceState.FAILED
        for it in ("ICE_FAILED", "ICE_TIMEOUT"):
            if it in types:
                _record("ice_state", ids_by_type.get(it, []))
    elif "ICE_CHECKING" in types:
        state.ice_state = IceState.CHECKING
        _record("ice_state", ids_by_type.get("ICE_CHECKING", []))
    else:
        state.ice_state = IceState.NOT_STARTED

    # ── Media State ──────────────────────────────────────────
    media_types = {"MEDIA_ESTABLISHED", "MEDIA_FLOWING", "P2P_ESTABLISHED"}
    media_found = media_types & types
    if media_found:
        state.media_state = MediaState.ESTABLISHED
        for mt in media_found:
            _record("media_state", ids_by_type.get(mt, []))
    elif state.ice_state == IceState.CONNECTED:
        state.media_state = MediaState.NOT_ESTABLISHED
        state.missing_evidence.append("media_state: ICE connected but no media event")
    elif state.ice_state == IceState.FAILED:
        state.media_state = MediaState.FAILED
    else:
        state.media_state = MediaState.UNKNOWN

    # ── Crash State ──────────────────────────────────────────
    if "JS_CRASH" in types:
        state.crash_state = CrashState.CRASH_DETECTED
        _record("crash_state", ids_by_type.get("JS_CRASH", []))
    else:
        state.crash_state = CrashState.NO_CRASH

    # ── Network State ────────────────────────────────────────
    if "TRANSPORT_EMPTY" in types:
        state.network_state = NetworkState.SOCKET_FAILURE
        _record("network_state", ids_by_type.get("TRANSPORT_EMPTY", []))
    elif "GSM_ACTIVE" in types:
        state.network_state = NetworkState.CHANGED
        _record("network_state", ids_by_type.get("GSM_ACTIVE", []))
    elif "NETWORK_INFO" in types:
        state.network_state = NetworkState.CHANGED
        _record("network_state", ids_by_type.get("NETWORK_INFO", []))
    else:
        state.network_state = NetworkState.STABLE

    # ── Termination State ────────────────────────────────────
    if "CALL_MISSED" in types:
        state.termination_state = TerminationState.MISSED
        _record("termination_state", ids_by_type.get("CALL_MISSED", []))
    elif "CALL_UNREACHABLE" in types:
        state.termination_state = TerminationState.UNREACHABLE
        _record("termination_state", ids_by_type.get("CALL_UNREACHABLE", []))
    elif "CALL_TERMINATED" in types:
        # Check termination reason from metadata
        for evt in enriched_events:
            if evt.event_type == EventType.CALL_TERMINATED:
                reason = evt.metadata.get("reason", "").lower()
                if "timeout" in reason:
                    state.termination_state = TerminationState.TIMEOUT
                elif "cancel" in reason or "hangup" in reason or "hang_up" in reason:
                    state.termination_state = TerminationState.USER_CANCEL
                else:
                    state.termination_state = TerminationState.REMOTE_CANCEL
                _record("termination_state", [evt.id])
                break
        if state.termination_state == TerminationState.UNKNOWN:
            state.termination_state = TerminationState.USER_CANCEL
            _record("termination_state", ids_by_type.get("CALL_TERMINATED", []))
    elif "JINGLE_TIMEOUT" in types:
        state.termination_state = TerminationState.TIMEOUT
        _record("termination_state", ids_by_type.get("JINGLE_TIMEOUT", []))

    # Time range from events
    if enriched_events:
        timestamps = [e.timestamp for e in enriched_events if e.timestamp]
        if timestamps:
            state.time_range = {"start": min(timestamps), "end": max(timestamps)}

    state.evidence_map = evidence_map
    return state

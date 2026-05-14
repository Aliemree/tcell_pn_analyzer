"""
NP_AI – VoIP Log Analysis System
FastAPI application entry point.
"""

from __future__ import annotations

import os
import re as _re
import sys
import tempfile
from typing import Optional

from fastapi import FastAPI, File, Form, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse

# Add backend directory to path
sys.path.insert(0, os.path.dirname(__file__))

from models.schemas import (
    AnalysisResult, AnalyzeCaseResponse, AnalyzeRequest, AnalyzeTxnRequest,
    Classification, EventType, HistoryEntry, TxnAnalysisResponse, UploadResponse,
    UploadPreviewResponse, FilePreviewInfo,
    ConfidenceBreakdown, ConsistencyResult, ActionItem, EvidenceLine,
    CriticalCase, CriticalScanResponse, SessionSummary, FullScanResponse,
    DashboardResponse,
)
from parser.log_parser import detect_platform, extract_from_zip, parse_log_content
from utils.zip_handler import extract_zip_safe, get_supported_files
from utils.file_utils import detect_file_type, is_null_or_corrupt, decode_content, estimate_line_count
from utils.platform_detector import detect_platform_detailed
from utils.preview_scanner import scan_content
from event_engine.engine import extract_events
from event_engine.time_filter import filter_events_by_time
from sessionizer.sessionizer import sessionize
from timeline.builder import build_timeline, get_call_duration
from rule_engine.rules import classify
from ai_explainer.explainer import generate_explanation
from ai_explainer.report_generator import generate_structured_report
from txn_analyzer.analyzer import analyze_by_txn
from storage.db import save_result, get_history, get_result_by_id
from utils.enriched_event_builder import enrich_events
from canonical.state_builder import build_canonical_state
from canonical.state_classifier import classify_from_state
from canonical.summary_generator import generate_technical_summary, generate_user_summary
from canonical.consistency_checker import check_consistency
from canonical.confidence_calculator import calculate_confidence
from canonical.action_plan_generator import generate_action_plan
from canonical.critical_detector import detect_critical_issues
from report.generator import (
    generate_executive_summary, generate_technical_report,
    generate_evidence_csv, generate_evidence_json,
)

# Event types that indicate an actual call (vs background XMPP keepalive)
_CALL_INDICATOR_EVENTS = {
    EventType.VOIP_PN, EventType.MISSED_CALL_PN,
    EventType.CALL_INITIATE, EventType.CALL_INCOMING, EventType.CALL_ACCEPT,
    EventType.RINGING, EventType.CONFERENCE_JOINED, EventType.CONFERENCE_WILL_JOIN,
    EventType.ICE_CONNECTED, EventType.ICE_FAILED, EventType.ICE_CHECKING,
    EventType.MEDIA_ESTABLISHED, EventType.P2P_ESTABLISHED, EventType.MEDIA_FLOWING,
    EventType.CALL_TERMINATED, EventType.CALL_MISSED, EventType.CALL_ERROR,
    EventType.CALL_UNREACHABLE, EventType.OFFER_SENT, EventType.OFFER_RECEIVED,
    EventType.ANSWER_RECEIVED, EventType.SETUP_TIME,
}


app = FastAPI(
    title="NP_AI – VoIP Log Analyzer",
    description="Production-grade VoIP log analysis for Push Notification, XMPP, and WebRTC call flows",
    version="1.0.0",
)

# CORS for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _extract_msisdn_from_filename(filename: str) -> Optional[str]:
    m = _re.match(r"(\d{10,12})", os.path.basename(filename))
    return m.group(1) if m else None


def _extract_b_client_from_content(content: str) -> Optional[str]:
    """Extract B client (log owner) MSISDN from raw log content.
    Scans registration and connection lines that identify the device owner.
    """
    # Android: bipUserId in VoIPSDK init params (most reliable for Android)
    m = _re.search(r'"bipUserId"\s*:\s*"(\d{10,12})"', content)
    if m:
        return m.group(1)
    # Android: bipUserId without quotes (older format)
    m = _re.search(r'bipUserId["\s:]+(\d{10,12})@', content)
    if m:
        return m.group(1)
    # iOS: myJid is: 905366555440@tims.turkcell.com.tr (most reliable for iOS)
    m = _re.search(r"myJid\s+is:\s*(\d{10,12})@", content)
    if m:
        return m.group(1)
    # Android: SendRegisterInteractor registerUser(905012794285
    m = _re.search(r"registerUser\((\d{10,12})", content)
    if m:
        return m.group(1)
    # Android: RegistrationPresenter msisdn : 905012794285
    m = _re.search(r"RegistrationPresenter.*msisdn\s*:\s*(\d{10,12})", content)
    if m:
        return m.group(1)
    # Android: RegisterPhoneVM simCardPhoneNumber: +905012794285
    m = _re.search(r"simCardPhoneNumber:\s*\+?(\d{10,12})", content)
    if m:
        return m.group(1)
    # Android: participants= [Participant[jid=@tims...
    # This is the B client (device owner) when it's an incoming call
    # Disambiguate: B client is in participants but NOT in callInitiator
    participants = set(_re.findall(r"participants=\s*\[Participant\[jid=(\d{10,12})@", content))
    initiators = set(_re.findall(r"callInitiator=\s*Participant\[jid=(\d{10,12})@", content))
    b_candidates = participants - initiators
    if b_candidates:
        return b_candidates.pop()
    # If all participants are also initiators, try handleInitiate exclusion
    incoming_callers = set(_re.findall(r"handleInitiate.*from:\s*(\d{10,12})@", content))
    b_candidates = participants - incoming_callers
    if b_candidates:
        return b_candidates.pop()
    # Last resort: first participant
    if participants:
        return participants.pop()
    return None


def _extract_remote_party(session, b_client: Optional[str] = None) -> tuple[Optional[str], Optional[str]]:
    """Extract A client (remote party) msisdn and call direction from session events.
    Works for both Android and iOS logs.
    b_client is used to exclude the device owner from callee detection.
    """
    callee = None
    direction = None

    for ev in session.events:
        meta = ev.metadata
        raw = ev.raw_line

        # ── Direction Detection ──
        if not direction:
            # Android: CallHistoryManager direction (1=outgoing, 2=incoming, 0=check call_status)
            d = meta.get("direction")
            if d == "1" or d == 1:
                direction = "outgoing"
            elif d == "2" or d == 2:
                direction = "incoming"
            elif d == "0" or d == 0:
                # direction=0 means check call_status field
                cs = meta.get("call_status", "").lower()
                if cs == "incoming":
                    direction = "incoming"
                elif cs == "outgoing":
                    direction = "outgoing"

        if not direction:
            # Android: CALL_INITIATE with from_jid means incoming (someone initiated TO us)
            if ev.event_type.value == "CALL_INITIATE" and meta.get("from_jid"):
                direction = "incoming"

        if not direction:
            # Android: P2PCallManager setCallState
            if "setCallState as OUTGOING" in raw:
                direction = "outgoing"
            elif "setCallState as INCOMING" in raw:
                direction = "incoming"

        if not direction:
            # iOS: [CallModule][Storage] - Inserting new session for incoming/outgoing call
            if "session for incoming call" in raw.lower():
                direction = "incoming"
            elif "session for outgoing call" in raw.lower():
                direction = "outgoing"

        if not direction:
            # iOS: ShowStartCallAction is Called for IncomingCall / OutgoingCall
            if "ShowStartCallAction" in raw:
                if "IncomingCall" in raw:
                    direction = "incoming"
                elif "OutgoingCall" in raw:
                    direction = "outgoing"

        if not direction:
            # iOS: Setup Time - ... for incoming/outgoing took
            m_dir = _re.search(r"Setup\s+Time.*for\s+(incoming|outgoing)\s+took", raw, _re.IGNORECASE)
            if m_dir:
                direction = m_dir.group(1).lower()

        # ── Callee (A Client) Detection ──
        if not callee:
            # Android: to_jid from metadata (outgoing call target)
            jid = meta.get("to_jid")
            if jid:
                m = _re.match(r"(\d{10,12})@", jid)
                if m:
                    callee = m.group(1)

        if not callee:
            # Android: from_jid from metadata (incoming call source)
            jid = meta.get("from_jid")
            if jid:
                m = _re.match(r"(\d{10,12})@", jid)
                if m:
                    callee = m.group(1)

        if not callee:
            # Android: callInitiator= Participant[jid=@tims...
            m = _re.search(r"callInitiator=\s*Participant\[jid=(\d{10,12})@", raw)
            if m:
                callee = m.group(1)

        if not callee:
            # Android: IncomingCallNotificationGenerator for jid: @
            m = _re.search(r"(?:IncomingCallNotification|showIncomingCall).*jid:\s*(\d{10,12})@", raw)
            if m:
                callee = m.group(1)

        if not callee:
            # Android: CallHistoryManager rawNumber
            m = _re.search(r"rawNumber:\s*\+?(\d{10,12})", raw)
            if m:
                callee = m.group(1)

        if not callee:
            # iOS: [CallModule][Message] - Initiate Message received from: @tims...
            m = _re.search(r"Initiate\s+[Mm]essage\s+(?:received\s+from|sent\s+to):\s*(\d{10,12})@", raw)
            if m:
                callee = m.group(1)

        if not callee:
            # iOS: bipRoomName contains initiator msisdn as prefix
            m = _re.search(r"bipRoomName.*?(\d{10,12})_[a-f0-9\-]+_call", raw)
            if m and m.group(1) != b_client:
                callee = m.group(1)

        if not callee:
            # iOS: JitsiConference "Will start/stop P2P with: 905XXXXXXXXX_uuid_call@conference"
            m = _re.search(r"P2P with:\s*(\d{10,12})_[a-f0-9\-]+_call@", raw)
            if m and m.group(1) != b_client:
                callee = m.group(1)

        if not callee:
            # iOS: [CallModule][Message] - Terminate/Initiate message ... from: 905XX@tims
            m = _re.search(r"\[CallModule\]\[Message\].*(?:from|to):\s*(\d{10,12})@", raw)
            if m and m.group(1) != b_client:
                callee = m.group(1)

        if not callee:
            # iOS: recipientJid: 905XXXXXXXXX@tims
            m = _re.search(r"recipientJid:\s*(\d{10,12})@", raw)
            if m and m.group(1) != b_client:
                callee = m.group(1)

        if not callee:
            # Android: P2PCallManager handleInitiate, from: @tims...
            m = _re.search(r"handleInitiate.*from:\s*(\d{10,12})@", raw)
            if m:
                callee = m.group(1)

        if callee and direction:
            break

    # If callee matches B client, it's wrong — search again excluding it
    if callee and b_client and callee == b_client:
        callee = None
        for ev in session.events:
            raw = ev.raw_line
            meta = ev.metadata
            # Try all callee patterns again, skip if matches b_client
            candidates = []
            jid = meta.get("to_jid") or meta.get("from_jid") or ""
            m = _re.match(r"(\d{10,12})@", jid)
            if m and m.group(1) != b_client:
                candidates.append(m.group(1))
            for pat in [
                r"callInitiator=\s*Participant\[jid=(\d{10,12})@",
                r"(?:IncomingCallNotification|showIncomingCall).*jid:\s*(\d{10,12})@",
                r"rawNumber:\s*\+?(\d{10,12})",
                r"handleInitiate.*from:\s*(\d{10,12})@",
                r"Initiate\s+[Mm]essage\s+(?:received\s+from|sent\s+to):\s*(\d{10,12})@",
                r"\[CallModule\]\[Message\].*(?:from|to):\s*(\d{10,12})@",
                r"recipientJid:\s*(\d{10,12})@",
                r"P2P with:\s*(\d{10,12})_[a-f0-9\-]+_call@",
                r"bipRoomName.*?(\d{10,12})_[a-f0-9\-]+_call",
            ]:
                for match in _re.finditer(pat, raw):
                    if match.group(1) != b_client:
                        candidates.append(match.group(1))
            if candidates:
                callee = candidates[0]
                break

    return callee, direction


def _count_call_resumes(session) -> int:
    """Count how many times the app was resumed (background→foreground) during this call session.
    Works for both Android and iOS.
    """
    count = 0
    for ev in session.events:
        raw = ev.raw_line
        # Android: JitsiActivity onResume (call screen resumed)
        if "JitsiActivity onResume" in raw:
            count += 1
        # Android: XmppConnectionManager "Calling from : onResume"
        elif "Calling from : onResume" in raw:
            count += 1
        # Android: VoIPSDK appState changed to: active (from background)
        elif "appState changed to: active" in raw:
            count += 1
        # iOS: applicationDidBecomeActive during call
        elif "applicationDidBecomeActive" in raw:
            count += 1
        # iOS: CallModule resumeCall or similar
        elif "[CallModule]" in raw and "resume" in raw.lower():
            count += 1
    # First "resume" is the initial activation, not a background→foreground cycle
    # Subtract 1 if count > 0 to get actual re-activations
    return max(0, count - 1)


def _extract_room_name_from_session(session) -> Optional[str]:
    """Extract room/conference name from session events.
    For iOS, bipRoomName is the primary source. For Android, it falls back to metadata.
    """
    # First check session-level room_name (Android typically has this)
    if session.room_name:
        return session.room_name
    # Scan events for bipRoomName or conference room patterns
    for ev in session.events:
        raw = ev.raw_line
        # iOS: "bipRoomName" : "905395952726_2a2d498b-f8fa-410b-8d15-16b377b75712_call"
        m = _re.search(r'"?bipRoomName"?\s*[=:]\s*"?(\d{10,12}_[a-f0-9\-]+_call)"?', raw)
        if m:
            return m.group(1)
        # iOS: JitsiConference Will start/stop P2P with: xxx_call@conference.meet.bip.com
        m = _re.search(r"P2P with:\s*(\d{10,12}_[a-f0-9\-]+_call)@", raw)
        if m:
            return m.group(1)
        # iOS: ChatRoom.js do leave xxx_call@conference
        m = _re.search(r"do leave\s+(\d{10,12}_[a-f0-9\-]+_call)@", raw)
        if m:
            return m.group(1)
        # Android: roomName in raw
        m = _re.search(r"roomName:\s*([a-f0-9\-]{36})", raw)
        if m:
            return m.group(1)
    return None


def _extract_a_client_from_content(content: str, b_client: Optional[str] = None) -> Optional[str]:
    """Extract A client (remote party) MSISDN from full log content.
    Used as fallback when session-level extraction fails (common in iOS).
    Prioritizes call-specific patterns over general contact patterns.
    """
    candidates = []
    # iOS/Android: callInitiator
    for m in _re.finditer(r"callInitiator=\s*Participant\[jid=(\d{10,12})@", content):
        if m.group(1) != b_client:
            candidates.append(m.group(1))
    if candidates:
        # Most frequent is the primary A client
        from collections import Counter
        return Counter(candidates).most_common(1)[0][0]
    
    # iOS: Initiate Message received from / sent to
    candidates = []
    for m in _re.finditer(r"Initiate\s+[Mm]essage\s+(?:received\s+from|sent\s+to):\s*(\d{10,12})@", content):
        if m.group(1) != b_client:
            candidates.append(m.group(1))
    if candidates:
        from collections import Counter
        return Counter(candidates).most_common(1)[0][0]

    # iOS: [CallModule][Message] from/to
    candidates = []
    for m in _re.finditer(r"\[CallModule\]\[Message\].*(?:from|to):\s*(\d{10,12})@", content):
        if m.group(1) != b_client:
            candidates.append(m.group(1))
    if candidates:
        from collections import Counter
        return Counter(candidates).most_common(1)[0][0]

    # Android: handleInitiate from
    candidates = []
    for m in _re.finditer(r"handleInitiate.*from:\s*(\d{10,12})@", content):
        if m.group(1) != b_client:
            candidates.append(m.group(1))
    if candidates:
        from collections import Counter
        return Counter(candidates).most_common(1)[0][0]

    # Android: IncomingCallNotification jid
    candidates = []
    for m in _re.finditer(r"(?:IncomingCallNotification|showIncomingCall).*jid:\s*(\d{10,12})@", content):
        if m.group(1) != b_client:
            candidates.append(m.group(1))
    if candidates:
        from collections import Counter
        return Counter(candidates).most_common(1)[0][0]

    # bipRoomName (exclude B client)
    candidates = []
    for m in _re.finditer(r"bipRoomName.*?(\d{10,12})_[a-f0-9\-]+_call", content):
        if m.group(1) != b_client:
            candidates.append(m.group(1))
    if candidates:
        from collections import Counter
        return Counter(candidates).most_common(1)[0][0]

    return None


def _analyze_log(
    content: str,
    filename: str = "",
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
) -> list[AnalysisResult]:
    """Core analysis pipeline for a single log file."""
    # 1. Parse
    platform, parsed_lines = parse_log_content(content)

    if not parsed_lines:
        return []

    # 2. Extract events
    events = extract_events(parsed_lines)

    if not events:
        return []

    # 3. Time filtering (if range provided)
    if start_time or end_time:
        events = filter_events_by_time(events, start_time, end_time)
        if not events:
            return []

    # 4. Sessionize
    sessions = sessionize(events, platform=platform)

    # 4.5. Filter out non-call sessions (background XMPP keepalive, etc.)
    sessions = [
        s for s in sessions
        if any(ev.event_type in _CALL_INDICATOR_EVENTS for ev in s.events)
    ]

    # 4.6. Extract B client MSISDN from full content (device owner)
    b_client_msisdn = _extract_b_client_from_content(content)

    # 4.7. Extract A client (remote party) from full content as fallback
    # Some iOS sessions don't have enough events to identify the remote party
    a_client_fallback = _extract_a_client_from_content(content, b_client_msisdn)

    # 5. Analyze each session
    results: list[AnalysisResult] = []
    for session in sessions:
        # Build timeline
        timeline = build_timeline(session)

        # Classify (rule-engine)
        classification, root_cause = classify(session)

        # Get duration
        duration = get_call_duration(session)

        # ── Canonical state analysis ──
        enriched = enrich_events(session.events)
        canonical_state = build_canonical_state(enriched, platform=platform)
        canonical_result = classify_from_state(canonical_state)

        # Use canonical classifier's result if more specific than rule-engine
        # (canonical uses evidence-based state machine with CALL_ANALYTICS ground truth)
        canonical_classification = _map_canonical_to_classification(canonical_result.classification)
        if canonical_classification and classification == Classification.UNKNOWN_FAILURE:
            classification = canonical_classification
            root_cause = canonical_result.explanation

        # ── Consistency check (Phase 5) ──
        high_severity_events = [e for e in enriched if e.severity in ("high", "critical")]
        evidence_count = len(high_severity_events)
        call_event_count = len(session.events)
        consistency = check_consistency(
            canonical_state, classification.value, evidence_count, call_event_count
        )

        # ── Confidence score (Phase 6) ──
        # Convert enriched events to EvidenceLine for the calculator
        evidence_lines = [
            EvidenceLine(
                event_id=e.id,
                importance="critical" if e.severity == "critical" else "high",
                timestamp=e.timestamp,
                event_type=e.event_type.value,
                source_file=e.source_file,
                line_number=e.line_number,
                matched_pattern=e.matched_pattern_name,
                explanation=e.explanation or "",
                category=e.event_category,
            )
            for e in high_severity_events
        ]
        confidence = calculate_confidence(
            canonical_state, evidence_lines, consistency, classification.value, call_event_count
        )

        # ── Action plan (Phase 7) ──
        actions = generate_action_plan(classification.value, canonical_state, evidence_count)

        # ── Extract caller/callee info ──
        caller_msisdn = _extract_msisdn_from_filename(filename)
        if not caller_msisdn:
            caller_msisdn = b_client_msisdn
        callee_msisdn, call_direction = _extract_remote_party(session, b_client=b_client_msisdn)

        # Session-level fallback: try room_name before file-level fallback
        if not callee_msisdn and room_name:
            _m_room = _re.match(r"(\d{10,12})_[a-f0-9\-]+_call", room_name)
            if _m_room and _m_room.group(1) != b_client_msisdn:
                callee_msisdn = _m_room.group(1)
        if not callee_msisdn:
            # Search session raw lines for any MSISDN pattern (session-scoped)
            for ev in session.events:
                _m_jid = _re.search(r"(?:from|to):\s*(\d{10,12})@", ev.raw_line)
                if _m_jid and _m_jid.group(1) != b_client_msisdn:
                    callee_msisdn = _m_jid.group(1)
                    break
        # File-level fallback only if single session
        if not callee_msisdn and len(sessions) == 1:
            callee_msisdn = a_client_fallback

        # ── Call resume count ──
        resume_count = _count_call_resumes(session)

        # ── Room name ──
        room_name = _extract_room_name_from_session(session)

        # Build result
        result = AnalysisResult(
            call_id=session.call_id,
            room_name=room_name,
            classification=classification,
            root_cause=root_cause,
            timeline=timeline,
            explanation="",
            platform=platform,
            call_duration_sec=duration,
            event_count=len(session.events),
            pn_status=canonical_state.pn_state.value,
            token_status=canonical_state.token_state.value,
            xmpp_status=canonical_state.xmpp_state.value,
            ice_status=canonical_state.ice_state.value,
            final_state=canonical_state.termination_state.value,
            secondary_issues=canonical_result.secondary_issues,
            caller_msisdn=caller_msisdn,
            callee_msisdn=callee_msisdn,
            call_direction=call_direction,
            call_resume_count=resume_count,
            consistency=consistency,
            confidence=confidence,
            action_items=actions,
        )

        # Generate explanation + structured report
        result.explanation = generate_explanation(result)
        result.structured_report = generate_structured_report(result)

        results.append(result)

    return results


def _map_canonical_to_classification(canonical_cls: str) -> Classification | None:
    """Map canonical classifier output to existing Classification enum."""
    mapping: dict[str, Classification] = {
        "CLIENT_CRASH": Classification.UNKNOWN_FAILURE,  # No dedicated enum yet
        "PN_FAILURE": Classification.PN_FAILURE,
        "RACE_CONDITION": Classification.RACE_CONDITION,
        "TOKEN_DELAY": Classification.RACE_CONDITION,
        "XMPP_FAILURE": Classification.XMPP_FAILURE,
        "GSM_CONFLICT": Classification.GSM_CONFLICT,
        "ICE_FAILURE": Classification.ICE_FAILURE,
        "MEDIA_FAILURE": Classification.NETWORK_FAILURE,
        "NETWORK_FAILURE": Classification.NETWORK_FAILURE,
        "CALL_MISSED": Classification.CALL_MISSED_CLASSIFICATION,
        "CALL_UNREACHABLE": Classification.CALL_UNREACHABLE_CLASSIFICATION,
        "TIMEOUT_FAILURE": Classification.TIMEOUT_FAILURE,
        "CALL_SUCCESS": Classification.CALL_SUCCESS,
        "NORMAL_USER_TERMINATION": Classification.CALL_SUCCESS,
    }
    return mapping.get(canonical_cls)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "NP_AI VoIP Log Analyzer"}


# ── Preview Upload ──────────────────────────────────────────
@app.post("/api/preview-upload", response_model=UploadPreviewResponse)
async def preview_upload(file: UploadFile = File(...)):
    """
    Upload a file for preview scanning.
    Returns file metadata, detected platform, content statistics,
    and warnings — WITHOUT running full analysis.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    filename = file.filename
    filename_lower = filename.lower()
    allowed_extensions = (".txt", ".log", ".zip")
    if not any(filename_lower.endswith(ext) for ext in allowed_extensions):
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Allowed: {', '.join(allowed_extensions)}"
        )

    raw_data = await file.read()
    if len(raw_data) > 50 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large. Maximum 50MB.")

    file_type = detect_file_type(filename, raw_data)
    is_zip = file_type == "zip"

    response = UploadPreviewResponse(
        uploaded_filename=filename,
        file_type=file_type,
        is_zip=is_zip,
        total_size_bytes=len(raw_data),
    )

    # Helper: determine if a file is relevant for VoIP call analysis
    def _is_call_relevant_file(filename: str) -> bool:
        """Only ApplicationLogs and AndroidAppLogs contain VoIP call data."""
        basename = os.path.basename(filename).lower()
        return any(basename.startswith(prefix) for prefix in (
            "applicationlogs", "androidapplogs",
        ))

    try:
        if is_zip:
            extraction = extract_zip_safe(raw_data)
            response.total_files_detected = extraction.total_files_in_zip
            response.supported_files_count = extraction.supported_count
            response.ignored_files_count = extraction.ignored_count
            response.corrupted_files_count = extraction.corrupted_count
            response.parse_warnings.extend(extraction.warnings)

            # Scan each supported file
            combined_lines = 0
            all_platforms = []
            for ef in extraction.files:
                call_relevant = _is_call_relevant_file(ef.filename)
                fi = FilePreviewInfo(
                    filename=ef.filename,
                    file_type="txt" if ef.is_supported else "unsupported",
                    size_bytes=ef.size,
                    is_supported=ef.is_supported,
                    is_call_relevant=call_relevant,
                    skip_reason=ef.skip_reason,
                )
                if ef.is_supported and ef.content:
                    # Platform detection per file
                    pdet = detect_platform_detailed(ef.content, filename=ef.filename)
                    fi.detected_platform = pdet.platform.value
                    fi.estimated_line_count = estimate_line_count(ef.content)
                    combined_lines += fi.estimated_line_count
                    all_platforms.append(pdet)

                    # Only scan call-relevant files for TxnIDs/identifiers
                    if call_relevant:
                        scan = scan_content(ef.content)
                        response.detected_txn_ids_count += scan.txn_id_count
                        response.detected_call_ids_count += scan.call_id_count
                        response.detected_room_names_count += scan.room_name_count
                        response.detected_jids_count += scan.jid_count
                        response.pn_related_lines_count += scan.pn_lines
                        response.xmpp_related_lines_count += scan.xmpp_lines
                        response.ice_related_lines_count += scan.ice_lines
                        response.crash_related_lines_count += scan.crash_lines
                        response.network_related_lines_count += scan.network_lines
                        response.call_related_lines_count += scan.call_lines
                        response.possible_call_sessions_count += scan.estimated_sessions
                        if scan.pii_detected:
                            response.pii_detected = True
                        # Timestamp range
                        if scan.min_timestamp and (not response.min_timestamp or scan.min_timestamp < response.min_timestamp):
                            response.min_timestamp = scan.min_timestamp
                        if scan.max_timestamp and (not response.max_timestamp or scan.max_timestamp > response.max_timestamp):
                            response.max_timestamp = scan.max_timestamp

                        # Persist actual identifier values into FilePreviewInfo
                        fi.detected_txn_ids = scan.txn_ids
                        fi.detected_call_ids = scan.call_ids_list
                        fi.detected_room_names = scan.room_names_list

                        # Accumulate unique txnIds for top-level response (capped at 50)
                        for tid in scan.txn_ids:
                            if tid not in response.detected_txn_ids:
                                response.detected_txn_ids.append(tid)
                        for cid in scan.call_ids_list:
                            if cid not in response.detected_call_ids:
                                response.detected_call_ids.append(cid)

                response.files.append(fi)

            response.estimated_line_count = combined_lines

            # Aggregate platform
            if all_platforms:
                from collections import Counter
                platform_counts = Counter(p.platform.value for p in all_platforms)
                dominant = platform_counts.most_common(1)[0]
                response.detected_platform = dominant[0]

        else:
            # Single file
            if is_null_or_corrupt(raw_data):
                response.success = False
                response.corrupted_files_count = 1
                response.supported_files_count = 0
                response.error = (
                    "Yüklediğiniz dosya okunamadı. Dosya bozuk veya boş veri içeriyor. "
                    "Lütfen BiP uygulama loglarını dışa aktararak tekrar deneyin."
                )
                return response

            content = decode_content(raw_data)
            response.estimated_line_count = estimate_line_count(content)

            # Platform
            pdet = detect_platform_detailed(content, filename=filename)
            response.detected_platform = pdet.platform.value
            response.platform_details = pdet.reason

            # Scan
            scan = scan_content(content)
            response.detected_txn_ids_count = scan.txn_id_count
            response.detected_call_ids_count = scan.call_id_count
            response.detected_room_names_count = scan.room_name_count
            response.detected_jids_count = scan.jid_count
            response.pn_related_lines_count = scan.pn_lines
            response.xmpp_related_lines_count = scan.xmpp_lines
            response.ice_related_lines_count = scan.ice_lines
            response.crash_related_lines_count = scan.crash_lines
            response.network_related_lines_count = scan.network_lines
            response.call_related_lines_count = scan.call_lines
            response.possible_call_sessions_count = scan.estimated_sessions
            response.pii_detected = scan.pii_detected
            response.min_timestamp = scan.min_timestamp
            response.max_timestamp = scan.max_timestamp
            response.detected_txn_ids = scan.txn_ids
            response.detected_call_ids = scan.call_ids_list

    except Exception as e:
        response.success = False
        response.error = f"Preview başarısız: {str(e)}"

    return response


@app.post("/api/analyze", response_model=UploadResponse)
async def analyze_log(
    file: UploadFile = File(...),
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
):
    """
    Upload a log file (.txt, .log) or ZIP archive for analysis.
    Optional query params: start_time, end_time for time range filtering.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    filename = file.filename.lower()

    # Validate file type
    allowed_extensions = (".txt", ".log", ".zip")
    if not any(filename.endswith(ext) for ext in allowed_extensions):
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Allowed: {', '.join(allowed_extensions)}"
        )

    # Read file content
    raw_data = await file.read()

    # Size limit: 50MB
    if len(raw_data) > 50 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large. Maximum 50MB.")

    try:
        all_results: list[AnalysisResult] = []

        if filename.endswith(".zip"):
            # Extract and analyze each log file from ZIP
            extracted = extract_from_zip(raw_data)
            if not extracted:
                return UploadResponse(
                    success=False,
                    results=[],
                    total_sessions=0,
                    error="No log files found in ZIP archive."
                )

            for name, content in extracted:
                results = _analyze_log(content, filename=name, start_time=start_time, end_time=end_time)
                all_results.extend(results)
        else:
            # Single text file
            try:
                content = raw_data.decode("utf-8")
            except UnicodeDecodeError:
                content = raw_data.decode("latin-1")

            all_results = _analyze_log(content, filename=file.filename or "", start_time=start_time, end_time=end_time)

        if not all_results:
            return UploadResponse(
                success=True,
                results=[],
                total_sessions=0,
                error="No VoIP call events detected in the uploaded log."
            )

        return UploadResponse(
            success=True,
            results=all_results,
            total_sessions=len(all_results),
        )

    except Exception as e:
        return UploadResponse(
            success=False,
            results=[],
            total_sessions=0,
            error=f"Analysis failed: {str(e)}"
        )


@app.post("/api/analyze-text", response_model=UploadResponse)
async def analyze_text(body: AnalyzeRequest):
    """
    Submit raw log text directly for analysis.
    Supports optional time filtering via start_time / end_time.

    Body: { "content": "...log text...", "start_time": "...", "end_time": "..." }
    """
    content = body.content
    if not content:
        raise HTTPException(status_code=400, detail="Missing 'content' field")

    if len(content) > 50 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Content too large. Maximum 50MB.")

    try:
        results = _analyze_log(
            content,
            start_time=body.start_time,
            end_time=body.end_time,
        )
        return UploadResponse(
            success=True,
            results=results,
            total_sessions=len(results),
        )
    except Exception as e:
        return UploadResponse(
            success=False,
            results=[],
            total_sessions=0,
            error=f"Analysis failed: {str(e)}"
        )


# ── TXN-ID Driven Analysis ─────────────────────────────────
@app.post("/api/analyze-txn", response_model=TxnAnalysisResponse)
async def analyze_txn(
    file: UploadFile = File(...),
    txn_id: str = Form(""),
    start_time: Optional[str] = Form(None),
    end_time: Optional[str] = Form(None),
):
    """
    Analyze a log file focused on a specific txnId.
    Returns the full PN lifecycle for that transaction.

    - file: log file (.txt, .log) or .zip
    - txn_id: the transaction ID to focus on (REQUIRED)
    - start_time, end_time: optional time range
    """
    if not txn_id or not txn_id.strip():
        raise HTTPException(status_code=400, detail="txn_id is required")

    txn_id = txn_id.strip()

    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    filename = file.filename.lower()
    allowed_extensions = (".txt", ".log", ".zip")
    if not any(filename.endswith(ext) for ext in allowed_extensions):
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Allowed: {', '.join(allowed_extensions)}"
        )

    raw_data = await file.read()
    if len(raw_data) > 50 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large. Maximum 50MB.")

    try:
        if filename.endswith(".zip"):
            extracted = extract_from_zip(raw_data)
            if not extracted:
                return TxnAnalysisResponse(found=False, txn_id=txn_id, error="No log files in ZIP.")

            for name, zip_content in extracted:
                if txn_id in zip_content:
                    result = analyze_by_txn(zip_content, txn_id, start_time, end_time)
                    return TxnAnalysisResponse(**result)
            return TxnAnalysisResponse(
                found=False, txn_id=txn_id,
                error=f"txnId '{txn_id}' not found in any file within the ZIP."
            )
        else:
            try:
                text_content = raw_data.decode("utf-8")
            except UnicodeDecodeError:
                text_content = raw_data.decode("latin-1")

            result = analyze_by_txn(text_content, txn_id, start_time, end_time)
            return TxnAnalysisResponse(**result)

    except Exception as e:
        return TxnAnalysisResponse(
            found=False, txn_id=txn_id,
            error=f"Analysis failed: {str(e)}"
        )


# ── Unified Case Analysis ──────────────────────────────────
@app.post("/api/analyze-case", response_model=AnalyzeCaseResponse)
async def analyze_case(
    file: UploadFile = File(...),
    txn_id: Optional[str] = None,
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
):
    """
    Unified analysis endpoint. Determines mode automatically:
    - txn_id provided → TXN mode (scoped to txnId ±30s)
    - start_time/end_time provided → TIME mode (scoped to range)
    - both provided → COMBINED mode (txnId first, then time filter)
    - none provided → returns error (no blind full-log analysis)
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    txn_id = txn_id.strip() if txn_id else None
    start_time = start_time.strip() if start_time else None
    end_time = end_time.strip() if end_time else None

    # Must have at least one filter
    if not txn_id and not start_time and not end_time:
        return AnalyzeCaseResponse(
            success=False,
            mode="none",
            error="At least one filter is required: txnId or time range. "
                  "Upload the file first, then specify filters and click Analyze.",
        )

    filename = file.filename.lower()
    allowed_extensions = (".txt", ".log", ".zip")
    if not any(filename.endswith(ext) for ext in allowed_extensions):
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Allowed: {', '.join(allowed_extensions)}"
        )

    raw_data = await file.read()
    if len(raw_data) > 50 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large. Maximum 50MB.")

    # Handle zip files
    if filename.endswith(".zip"):
        extraction = extract_zip_safe(raw_data)
        supported = get_supported_files(extraction)
        if not supported:
            return AnalyzeCaseResponse(
                success=False, mode="none",
                error="ZIP dosyasında desteklenen log dosyası bulunamadı.",
            )
        # Combine all supported file contents
        content = "\n".join(text for _, text in supported)
    else:
        if is_null_or_corrupt(raw_data):
            return AnalyzeCaseResponse(
                success=False, mode="none",
                error="Dosya okunamadı. Dosya bozuk veya boş veri içeriyor.",
            )
        content = decode_content(raw_data)

    filters_applied = {
        "txn_id": txn_id,
        "start_time": start_time,
        "end_time": end_time,
    }

    try:
        # ── MODE: TXN (with optional time) ──
        if txn_id:
            mode = "combined" if (start_time or end_time) else "txn"
            result = analyze_by_txn(content, txn_id, start_time, end_time)

            if not result.get("found"):
                return AnalyzeCaseResponse(
                    success=False, mode=mode, txn_id=txn_id,
                    error=result.get("error", f"txnId '{txn_id}' not found."),
                    filters_applied=filters_applied,
                )

            # Persist to SQLite
            ar = result.get("analysis_result")

            # ── Enrich analysis_result with caller/callee info ──
            if ar:
                # B client (log owner) from filename or content
                b_client = _extract_msisdn_from_filename(file.filename or "")
                if not b_client:
                    b_client = _extract_b_client_from_content(content)
                ar.caller_msisdn = b_client

                # A client (remote party) — build a lightweight session for extraction
                from models.schemas import CallSession as _CS, LogEvent as _LE
                _mini_session = _CS(
                    session_id="txn_enrich",
                    call_id=ar.call_id,
                    room_name=ar.room_name,
                    events=[],
                    platform=ar.platform,
                )
                # Re-parse context lines from result for direction/callee detection
                _ctx_content = result.get("_context_content", "")
                if _ctx_content:
                    _, _parsed = parse_log_content(_ctx_content)
                    _evts = extract_events(_parsed) if _parsed else []
                    _mini_session.events = _evts
                callee, direction = _extract_remote_party(_mini_session, b_client=b_client)
                ar.callee_msisdn = callee
                ar.call_direction = direction

                # Fallback direction: VoIP PN received means incoming call
                if not ar.call_direction:
                    pn_st = result.get("pn_status", "")
                    if pn_st in ("RECEIVED", "INFERRED"):
                        ar.call_direction = "incoming"
                    elif result.get("flow", {}).get("call_initiate") and not result.get("flow", {}).get("ringing"):
                        ar.call_direction = "outgoing"

                # Fallback callee from room_name (iOS room format: MSISDN_uuid_call)
                if not ar.callee_msisdn and ar.room_name:
                    _m = _re.match(r"(\d{10,12})_[a-f0-9\-]+_call", ar.room_name)
                    if _m and _m.group(1) != b_client:
                        ar.callee_msisdn = _m.group(1)

                # Fallback callee from raw context content (iOS remoteJabberID, etc.)
                if not ar.callee_msisdn and _ctx_content:
                    for _pat in [
                        r"remoteJabberID.*?(\d{10,12})@",
                        r"jabberID:\s*(\d{10,12})@",
                        r"remote\s+(?:party|msisdn|number).*?(\d{10,12})",
                        r"Initiate\s+[Mm]essage\s+(?:received\s+from|sent\s+to):\s*(\d{10,12})@",
                        r"\[CallModule\]\[Message\].*(?:from|to):\s*(\d{10,12})@",
                        r"recipientJid:\s*(\d{10,12})@",
                    ]:
                        _cm = _re.search(_pat, _ctx_content, _re.IGNORECASE)
                        if _cm and _cm.group(1) != b_client:
                            ar.callee_msisdn = _cm.group(1)
                            break

            history_id = save_result(
                txn_id=txn_id,
                filename=file.filename,
                mode=mode,
                start_time=start_time,
                end_time=end_time,
                classification=result.get("classification"),
                root_cause=result.get("root_cause"),
                summary=result.get("summary"),
                pn_status=result.get("pn_status"),
                call_id=result.get("call_ids", [None])[0] if result.get("call_ids") else None,
                room_name=result.get("room_names", [None])[0] if result.get("room_names") else None,
                event_count=result.get("total_events", 0),
                result_json=ar.model_dump_json() if ar else None,
            )

            return AnalyzeCaseResponse(
                success=True,
                mode=mode,
                txn_id=txn_id,
                pn_status=result.get("pn_status"),
                pn_timestamp=result.get("pn_timestamp"),
                call_ids=result.get("call_ids", []),
                room_names=result.get("room_names", []),
                flow=result.get("flow"),
                classification=result.get("classification"),
                root_cause=result.get("root_cause"),
                summary=result.get("summary"),
                context_lines_count=result.get("context_lines_count", 0),
                total_events=result.get("total_events", 0),
                secondary_issues=result.get("secondary_issues", []),
                analysis_result=ar,
                filters_applied=filters_applied,
                history_id=history_id,
            )

        # ── MODE: TIME RANGE ONLY ──
        else:
            mode = "time"
            results = _analyze_log(
                content,
                filename=file.filename or "",
                start_time=start_time,
                end_time=end_time,
            )

            # Persist each result
            history_id = None
            for r in results:
                history_id = save_result(
                    filename=file.filename,
                    mode=mode,
                    start_time=start_time,
                    end_time=end_time,
                    classification=r.classification.value if r.classification else None,
                    root_cause=r.root_cause,
                    pn_status=r.pn_status,
                    call_id=r.call_id,
                    room_name=r.room_name,
                    event_count=r.event_count,
                    result_json=r.model_dump_json(),
                )

            if not results:
                return AnalyzeCaseResponse(
                    success=True, mode=mode,
                    error="No VoIP call events found in the specified time range.",
                    filters_applied=filters_applied,
                )

            return AnalyzeCaseResponse(
                success=True,
                mode=mode,
                results=results,
                total_sessions=len(results),
                filters_applied=filters_applied,
                history_id=history_id,
            )

    except Exception as e:
        return AnalyzeCaseResponse(
            success=False, mode="error",
            error=f"Analysis failed: {str(e)}",
            filters_applied=filters_applied,
        )


# ── History ─────────────────────────────────────────────────
@app.get("/api/history")
async def history(limit: int = 50):
    """Get recent analysis history."""
    rows = get_history(limit=limit)
    return {"history": rows}


@app.get("/api/history/{row_id}")
async def history_detail(row_id: int):
    """Get a single historical result by id."""
    row = get_result_by_id(row_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    return row


# ── Export ──────────────────────────────────────────────────
import csv
import io
import json as _json
from pydantic import BaseModel as _BaseModel

class ExportRequest(_BaseModel):
    results: list[dict]
    format: str = "csv"  # csv | json


@app.post("/api/export")
async def export_results(req: ExportRequest):
    """Export analysis results as CSV or JSON file."""
    if not req.results:
        raise HTTPException(status_code=400, detail="No results to export")

    if req.format == "json":
        content = _json.dumps(req.results, ensure_ascii=False, indent=2)
        return StreamingResponse(
            io.BytesIO(content.encode("utf-8")),
            media_type="application/json",
            headers={"Content-Disposition": "attachment; filename=analysis_results.json"},
        )

    # CSV export
    csv_fields = [
        "session", "platform", "classification", "root_cause",
        "pn_status", "token_status", "xmpp_status", "ice_status",
        "final_state", "call_duration_sec", "event_count", "secondary_issues",
    ]
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=csv_fields, extrasaction="ignore")
    writer.writeheader()
    for i, r in enumerate(req.results):
        row = {
            "session": i + 1,
            "platform": r.get("platform", ""),
            "classification": r.get("classification", ""),
            "root_cause": r.get("root_cause", ""),
            "pn_status": r.get("pn_status", ""),
            "token_status": r.get("token_status", ""),
            "xmpp_status": r.get("xmpp_status", ""),
            "ice_status": r.get("ice_status", ""),
            "final_state": r.get("final_state", ""),
            "call_duration_sec": r.get("call_duration_sec", ""),
            "event_count": r.get("event_count", ""),
            "secondary_issues": "; ".join(r.get("secondary_issues", [])),
        }
        writer.writerow(row)

    csv_bytes = buf.getvalue().encode("utf-8-sig")  # BOM for Excel compat
    return StreamingResponse(
        io.BytesIO(csv_bytes),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=analysis_results.csv"},
    )


# ── Scan Critical Cases ─────────────────────────────────────
@app.post("/api/scan-critical", response_model=CriticalScanResponse)
async def scan_critical(file: UploadFile = File(...)):
    """
    Scan a log file for critical cases. Analyzes all sessions and
    returns those with critical/high severity issues.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    raw_data = await file.read()
    if len(raw_data) > 50 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large. Maximum 50MB.")

    filename = file.filename.lower()
    if filename.endswith(".zip"):
        extraction = extract_zip_safe(raw_data)
        supported = get_supported_files(extraction)
        if not supported:
            return CriticalScanResponse(success=False, error="ZIP'te desteklenen dosya bulunamadı.")
        content = "\n".join(text for _, text in supported)
    else:
        if is_null_or_corrupt(raw_data):
            return CriticalScanResponse(success=False, error="Dosya bozuk veya boş.")
        content = decode_content(raw_data)

    try:
        results = _analyze_log(content, filename=file.filename or "")
        critical_cases: list[CriticalCase] = []
        classification_counts: dict[str, int] = {}

        for r in results:
            cls_val = r.classification.value
            classification_counts[cls_val] = classification_counts.get(cls_val, 0) + 1

            # Build lightweight state for critical detection
            from models.schemas import CanonicalAnalysisState, PnState, IceState
            state = CanonicalAnalysisState(platform=r.platform)
            _pn_map = {"RECEIVED": PnState.RECEIVED, "VoIP PN Received": PnState.RECEIVED,
                       "INFERRED": PnState.INFERRED, "NOT_FOUND": PnState.NOT_FOUND,
                       "Not Received": PnState.NOT_FOUND, "N/A (Outgoing Call)": PnState.OUTGOING}
            state.pn_state = _pn_map.get(r.pn_status or "", PnState.UNKNOWN)
            _ice_map = {"CONNECTED": IceState.CONNECTED, "FAILED": IceState.FAILED,
                        "NOT_STARTED": IceState.NOT_STARTED, "CHECKING": IceState.CHECKING}
            state.ice_state = _ice_map.get(r.ice_status or "", IceState.UNKNOWN)

            case = detect_critical_issues(
                state=state,
                classification=cls_val,
                confidence=0.0,
                timestamp=r.timeline[0].timestamp if r.timeline else None,
                source_file=file.filename,
            )
            if case:
                critical_cases.append(case)

        top_issues = sorted(classification_counts.keys(),
                           key=lambda k: classification_counts[k], reverse=True)[:5]

        return CriticalScanResponse(
            success=True,
            total_sessions=len(results),
            critical_sessions=len(critical_cases),
            grouped_by_classification=classification_counts,
            top_issues=top_issues,
            critical_cases=critical_cases,
        )
    except Exception as e:
        return CriticalScanResponse(success=False, error=str(e))


# ── Scan All Sessions ────────────────────────────────────────
@app.post("/api/scan-all", response_model=FullScanResponse)
async def scan_all(file: UploadFile = File(...)):
    """Scan all call sessions in a log file."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    raw_data = await file.read()
    if len(raw_data) > 50 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large. Maximum 50MB.")

    filename = file.filename.lower()
    if filename.endswith(".zip"):
        extraction = extract_zip_safe(raw_data)
        supported = get_supported_files(extraction)
        if not supported:
            return FullScanResponse(success=False, error="ZIP'te desteklenen dosya bulunamadı.")
        content = "\n".join(text for _, text in supported)
    else:
        if is_null_or_corrupt(raw_data):
            return FullScanResponse(success=False, error="Dosya bozuk veya boş.")
        content = decode_content(raw_data)

    try:
        results = _analyze_log(content, filename=file.filename or "")
        sessions: list[SessionSummary] = []
        success_count = 0
        failure_count = 0
        root_dist: dict[str, int] = {}

        for i, r in enumerate(results):
            cls_val = r.classification.value
            root_dist[cls_val] = root_dist.get(cls_val, 0) + 1
            is_success = cls_val in ("CALL_SUCCESS", "NORMAL_USER_TERMINATION")
            if is_success:
                success_count += 1
            else:
                failure_count += 1

            sessions.append(SessionSummary(
                session_id=f"session_{i+1}",
                start_time=r.timeline[0].timestamp if r.timeline else None,
                end_time=r.timeline[-1].timestamp if r.timeline else None,
                event_count=r.event_count,
                classification=cls_val,
                severity="info" if is_success else "high",
                confidence=0.0,
                is_critical=not is_success,
            ))

        return FullScanResponse(
            success=True,
            detected_call_sessions=len(results),
            sessions=sessions,
            success_count=success_count,
            failure_count=failure_count,
            root_cause_distribution=root_dist,
        )
    except Exception as e:
        return FullScanResponse(success=False, error=str(e))


# ── Dashboard ────────────────────────────────────────────────
@app.get("/api/dashboard", response_model=DashboardResponse)
async def dashboard():
    """Get dashboard statistics from analysis history."""
    from datetime import datetime, timedelta
    import sqlite3

    db_path = os.path.join(os.path.dirname(__file__), "analysis_results.db")
    if not os.path.exists(db_path):
        return DashboardResponse()

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    try:
        total = conn.execute("SELECT COUNT(*) as c FROM analysis_history").fetchone()["c"]
        week_ago = (datetime.now() - timedelta(days=7)).isoformat()
        last7 = conn.execute(
            "SELECT COUNT(*) as c FROM analysis_history WHERE created_at >= ?", (week_ago,)
        ).fetchone()["c"]

        pn_count = conn.execute(
            "SELECT COUNT(*) as c FROM analysis_history WHERE classification LIKE '%PN%'"
        ).fetchone()["c"]
        xmpp_count = conn.execute(
            "SELECT COUNT(*) as c FROM analysis_history WHERE classification LIKE '%XMPP%'"
        ).fetchone()["c"]
        ice_media = conn.execute(
            "SELECT COUNT(*) as c FROM analysis_history WHERE classification LIKE '%ICE%' OR classification LIKE '%MEDIA%'"
        ).fetchone()["c"]
        crash_count = conn.execute(
            "SELECT COUNT(*) as c FROM analysis_history WHERE classification LIKE '%CRASH%'"
        ).fetchone()["c"]
        critical = conn.execute(
            "SELECT COUNT(*) as c FROM analysis_history WHERE classification NOT IN ('CALL_SUCCESS', 'NORMAL_USER_TERMINATION') AND classification IS NOT NULL"
        ).fetchone()["c"]

        top_causes_rows = conn.execute(
            "SELECT classification, COUNT(*) as cnt FROM analysis_history WHERE classification IS NOT NULL GROUP BY classification ORDER BY cnt DESC LIMIT 5"
        ).fetchall()
        top_root_causes = [{"classification": r["classification"], "count": r["cnt"]} for r in top_causes_rows]

        recent_rows = conn.execute(
            "SELECT id, created_at, txn_id, filename, mode, classification, pn_status, call_id, event_count, summary FROM analysis_history ORDER BY id DESC LIMIT 10"
        ).fetchall()
        recent = [HistoryEntry(**dict(r)) for r in recent_rows]

        return DashboardResponse(
            total_analyses=total,
            last_7_days_analyses=last7,
            critical_cases_count=critical,
            pn_problem_count=pn_count,
            xmpp_problem_count=xmpp_count,
            ice_media_problem_count=ice_media,
            crash_count=crash_count,
            average_confidence=0.0,
            recent_analyses=recent,
            top_root_causes=top_root_causes,
        )
    finally:
        conn.close()


# ── History Filters ──────────────────────────────────────────
@app.get("/api/history-filtered")
async def history_filtered(
    classification: Optional[str] = None,
    severity: Optional[str] = None,
    platform: Optional[str] = None,
    txn_id: Optional[str] = None,
    call_id: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    sort_by: str = "id",
    sort_order: str = "desc",
    limit: int = 50,
    offset: int = 0,
):
    """Get history with filters and pagination."""
    import sqlite3
    db_path = os.path.join(os.path.dirname(__file__), "analysis_results.db")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    try:
        conditions: list[str] = []
        params: list = []

        if classification:
            conditions.append("classification = ?")
            params.append(classification)
        if txn_id:
            conditions.append("txn_id LIKE ?")
            params.append(f"%{txn_id}%")
        if call_id:
            conditions.append("call_id LIKE ?")
            params.append(f"%{call_id}%")
        if start_date:
            conditions.append("created_at >= ?")
            params.append(start_date)
        if end_date:
            conditions.append("created_at <= ?")
            params.append(end_date)

        where_clause = " AND ".join(conditions) if conditions else "1=1"
        allowed_sorts = {"id", "created_at", "classification"}
        sort_col = sort_by if sort_by in allowed_sorts else "id"
        order = "ASC" if sort_order.lower() == "asc" else "DESC"

        count_q = f"SELECT COUNT(*) as c FROM analysis_history WHERE {where_clause}"
        total_count = conn.execute(count_q, params).fetchone()["c"]

        query = f"""
            SELECT id, created_at, txn_id, filename, mode, classification,
                   pn_status, call_id, event_count, summary
            FROM analysis_history
            WHERE {where_clause}
            ORDER BY {sort_col} {order}
            LIMIT ? OFFSET ?
        """
        rows = conn.execute(query, params + [limit, offset]).fetchall()
        history_list = [dict(r) for r in rows]

        return {"history": history_list, "total_count": total_count, "limit": limit, "offset": offset}
    finally:
        conn.close()


# ── History Delete ───────────────────────────────────────────
@app.delete("/api/history/{history_id}")
async def delete_history(history_id: int):
    """Delete a history entry."""
    import sqlite3
    db_path = os.path.join(os.path.dirname(__file__), "analysis_results.db")
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.execute("DELETE FROM analysis_history WHERE id = ?", (history_id,))
        conn.commit()
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Not found")
        return {"deleted": True}
    finally:
        conn.close()


# ── Report Endpoints ─────────────────────────────────────────
@app.get("/api/report/{analysis_id}/executive")
async def report_executive(analysis_id: int):
    """Generate executive summary report."""
    row = get_result_by_id(analysis_id)
    if not row:
        raise HTTPException(status_code=404, detail="Analysis not found")
    result_json = row.get("result_json")
    if not result_json:
        raise HTTPException(status_code=404, detail="No detailed result stored")
    result = AnalysisResult.model_validate_json(result_json)
    actions = generate_action_plan(result.classification.value)
    md = generate_executive_summary(result, actions=actions)
    return {"format": "markdown", "content": md}


@app.get("/api/report/{analysis_id}/technical")
async def report_technical(analysis_id: int):
    """Generate technical report."""
    row = get_result_by_id(analysis_id)
    if not row:
        raise HTTPException(status_code=404, detail="Analysis not found")
    result_json = row.get("result_json")
    if not result_json:
        raise HTTPException(status_code=404, detail="No detailed result stored")
    result = AnalysisResult.model_validate_json(result_json)
    md = generate_technical_report(result)
    return {"format": "markdown", "content": md}


@app.get("/api/report/{analysis_id}/full")
async def report_full(analysis_id: int):
    """Export full analysis as JSON."""
    row = get_result_by_id(analysis_id)
    if not row:
        raise HTTPException(status_code=404, detail="Analysis not found")
    return row
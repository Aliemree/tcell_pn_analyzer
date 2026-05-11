from __future__ import annotations

from enum import Enum
from typing import Optional
from pydantic import BaseModel


# ── Event Types ─────────────────────────────────────────────
class EventType(str, Enum):
    # Push Notification
    PN_RECEIVED = "PN_RECEIVED"
    PN_DISPLAYED = "PN_DISPLAYED"
    VOIP_PN = "VOIP_PN"
    MISSED_CALL_PN = "MISSED_CALL_PN"
    # App Lifecycle
    APP_WAKE = "APP_WAKE"
    APP_LAUNCH = "APP_LAUNCH"
    WAKE_LOCK = "WAKE_LOCK"
    # Token
    TOKEN_READY = "TOKEN_READY"
    TOKEN_MISSING = "TOKEN_MISSING"
    # XMPP
    XMPP_CONNECTING = "XMPP_CONNECTING"
    XMPP_CONNECTED = "XMPP_CONNECTED"
    XMPP_PING = "XMPP_PING"
    XMPP_ERROR = "XMPP_ERROR"
    XMPP_TIMEOUT = "XMPP_TIMEOUT"
    # Call Setup (BiP-specific)
    CALL_INITIATE = "CALL_INITIATE"
    CALL_INCOMING = "CALL_INCOMING"
    CALL_ACCEPT = "CALL_ACCEPT"
    RINGING = "RINGING"
    # Conference / Room
    ROOM_JOINED = "ROOM_JOINED"
    CONFERENCE_WILL_JOIN = "CONFERENCE_WILL_JOIN"
    CONFERENCE_JOINED = "CONFERENCE_JOINED"
    # Signaling (SDP / Jingle)
    OFFER_SENT = "OFFER_SENT"
    OFFER_RECEIVED = "OFFER_RECEIVED"
    ANSWER_RECEIVED = "ANSWER_RECEIVED"
    OFFER_ANSWERED = "OFFER_ANSWERED"
    # ICE / DTLS
    ICE_CHECKING = "ICE_CHECKING"
    ICE_CONNECTED = "ICE_CONNECTED"
    ICE_FAILED = "ICE_FAILED"
    DTLS_SUCCESS = "DTLS_SUCCESS"
    DTLS_FAILED = "DTLS_FAILED"
    # Media
    MEDIA_FLOWING = "MEDIA_FLOWING"
    MEDIA_ESTABLISHED = "MEDIA_ESTABLISHED"
    P2P_ESTABLISHED = "P2P_ESTABLISHED"
    # Call State
    CALL_ACTIVE = "CALL_ACTIVE"
    CALL_TERMINATED = "CALL_TERMINATED"
    CALL_FAILED = "CALL_FAILED"
    CALL_MISSED = "CALL_MISSED"
    CALL_ERROR = "CALL_ERROR"
    CALL_UNREACHABLE = "CALL_UNREACHABLE"
    CALL_ANSWERED = "CALL_ANSWERED"
    # Timing
    SETUP_TIME = "SETUP_TIME"
    ICE_TIMEOUT = "ICE_TIMEOUT"
    # Network / GSM
    GSM_ACTIVE = "GSM_ACTIVE"
    TRANSPORT_EMPTY = "TRANSPORT_EMPTY"
    NETWORK_INFO = "NETWORK_INFO"
    # Advanced errors
    JINGLE_TIMEOUT = "JINGLE_TIMEOUT"
    JS_CRASH = "JS_CRASH"
    # iOS-specific PN
    VOIP_PN_IOS = "VOIP_PN_IOS"
    CALLKIT_INCOMING = "CALLKIT_INCOMING"


# ── Classification ──────────────────────────────────────────
class Classification(str, Enum):
    CALL_SUCCESS = "CALL_SUCCESS"
    NORMAL_USER_TERMINATION = "NORMAL_USER_TERMINATION"
    PN_FAILURE = "PN_FAILURE"
    RACE_CONDITION = "RACE_CONDITION"
    NETWORK_FAILURE = "NETWORK_FAILURE"
    GSM_CONFLICT = "GSM_CONFLICT"
    ICE_FAILURE = "ICE_FAILURE"
    OFFER_FAILURE = "OFFER_FAILURE"
    TIMEOUT_FAILURE = "TIMEOUT_FAILURE"
    UNKNOWN_FAILURE = "UNKNOWN_FAILURE"
    OFFER_TIMEOUT = "OFFER_TIMEOUT"
    CALL_MISSED_CLASSIFICATION = "CALL_MISSED"
    CALL_UNREACHABLE_CLASSIFICATION = "CALL_UNREACHABLE"
    XMPP_FAILURE = "XMPP_FAILURE"
    DTLS_FAILURE = "DTLS_FAILURE"
    MEDIA_FAILURE = "MEDIA_FAILURE"
    CLIENT_CRASH = "CLIENT_CRASH"
    TOKEN_DELAY = "TOKEN_DELAY"


# ── Data Models ─────────────────────────────────────────────
class LogEvent(BaseModel):
    timestamp: str
    event_type: EventType
    raw_line: str
    metadata: dict = {}


class CallSession(BaseModel):
    session_id: str
    call_id: Optional[str] = None
    room_name: Optional[str] = None
    events: list[LogEvent] = []
    platform: str = "unknown"


class TimelineEntry(BaseModel):
    timestamp: str
    event_type: EventType
    description: str
    delta_ms: Optional[int] = None


class AnalysisResult(BaseModel):
    call_id: Optional[str] = None
    room_name: Optional[str] = None
    classification: Classification
    root_cause: str
    timeline: list[TimelineEntry]
    explanation: str
    platform: str = "unknown"
    call_duration_sec: Optional[float] = None
    event_count: int = 0
    time_range: Optional[str] = None
    pn_status: Optional[str] = None
    token_status: Optional[str] = None
    xmpp_status: Optional[str] = None
    ice_status: Optional[str] = None
    final_state: Optional[str] = None
    structured_report: Optional[str] = None
    secondary_issues: list[str] = []


class AnalyzeRequest(BaseModel):
    content: str
    start_time: Optional[str] = None
    end_time: Optional[str] = None


class AnalyzeTxnRequest(BaseModel):
    txn_id: str
    start_time: Optional[str] = None
    end_time: Optional[str] = None


class TxnAnalysisResponse(BaseModel):
    found: bool
    txn_id: str
    error: Optional[str] = None
    pn_status: Optional[str] = None
    pn_timestamp: Optional[str] = None
    call_ids: list[str] = []
    room_names: list[str] = []
    jids: list[str] = []
    flow: Optional[dict] = None
    classification: Optional[str] = None
    root_cause: Optional[str] = None
    summary: Optional[str] = None
    context_lines_count: int = 0
    total_events: int = 0
    secondary_issues: list[str] = []
    analysis_result: Optional[AnalysisResult] = None


class UploadResponse(BaseModel):
    success: bool
    results: list[AnalysisResult]
    total_sessions: int
    error: Optional[str] = None


class AnalyzeCaseResponse(BaseModel):
    """Unified response for /api/analyze-case."""
    success: bool
    mode: str  # "txn", "time", "full"
    error: Optional[str] = None
    # TXN analysis fields
    txn_id: Optional[str] = None
    pn_status: Optional[str] = None
    pn_timestamp: Optional[str] = None
    call_ids: list[str] = []
    room_names: list[str] = []
    flow: Optional[dict] = None
    classification: Optional[str] = None
    root_cause: Optional[str] = None
    summary: Optional[str] = None
    context_lines_count: int = 0
    total_events: int = 0
    secondary_issues: list[str] = []
    # Standard result (works for all modes)
    analysis_result: Optional[AnalysisResult] = None
    # Multiple results (for time-range mode finding multiple PN cases)
    results: list[AnalysisResult] = []
    total_sessions: int = 0
    # Filters applied
    filters_applied: Optional[dict] = None
    # Storage
    history_id: Optional[int] = None


class HistoryEntry(BaseModel):
    id: int
    created_at: str
    txn_id: Optional[str] = None
    filename: Optional[str] = None
    mode: str
    classification: Optional[str] = None
    pn_status: Optional[str] = None
    call_id: Optional[str] = None
    event_count: int = 0
    summary: Optional[str] = None


# ── Upload Preview ──────────────────────────────────────────
class FilePreviewInfo(BaseModel):
    """Info about a single file in a zip or standalone upload."""
    filename: str
    file_type: str  # "txt", "log", "unsupported"
    size_bytes: int = 0
    is_supported: bool = True
    skip_reason: Optional[str] = None
    detected_platform: Optional[str] = None
    estimated_line_count: int = 0


class UploadPreviewResponse(BaseModel):
    """Response for the preview-upload endpoint."""
    success: bool = True
    uploaded_filename: str = ""
    file_type: str = ""  # "txt", "log", "zip"
    is_zip: bool = False

    # File counts
    total_files_detected: int = 1
    supported_files_count: int = 1
    ignored_files_count: int = 0
    corrupted_files_count: int = 0

    # Size & lines
    total_size_bytes: int = 0
    estimated_line_count: int = 0

    # Platform
    detected_platform: Optional[str] = None
    platform_confidence: int = 0
    platform_details: Optional[str] = None

    # Time range
    min_timestamp: Optional[str] = None
    max_timestamp: Optional[str] = None

    # Content counts
    detected_txn_ids_count: int = 0
    detected_call_ids_count: int = 0
    detected_room_names_count: int = 0
    detected_jids_count: int = 0

    # Category line counts
    pn_related_lines_count: int = 0
    xmpp_related_lines_count: int = 0
    ice_related_lines_count: int = 0
    crash_related_lines_count: int = 0
    network_related_lines_count: int = 0
    call_related_lines_count: int = 0

    # Estimates
    possible_call_sessions_count: int = 0

    # Warnings
    parse_warnings: list[str] = []
    security_warnings: list[str] = []
    pii_detected: bool = False

    # File details (for zip)
    files: list[FilePreviewInfo] = []

    # Error
    error: Optional[str] = None

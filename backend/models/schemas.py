from __future__ import annotations

import uuid as _uuid
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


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
    # iOS NSE (Notification Service Extension)
    NSE_PN_RECEIVED = "NSE_PN_RECEIVED"
    NSE_XMPP_CONNECTED = "NSE_XMPP_CONNECTED"
    NSE_XMPP_DISCONNECTED = "NSE_XMPP_DISCONNECTED"
    NSE_COMPLETED = "NSE_COMPLETED"
    NSE_PN_DISPLAYED = "NSE_PN_DISPLAYED"
    # Call Analytics (ground truth from SDK)
    CALL_ANALYTICS = "CALL_ANALYTICS"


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
    line_number: Optional[int] = None
    source_file: Optional[str] = None
    matched_pattern_name: Optional[str] = None
    event_category: Optional[str] = None


# ── Evidence-Based Event Models (Phase 3) ───────────────────

class RelatedIdentifiers(BaseModel):
    """Identifiers found in a log line or event context."""
    txn_id: Optional[str] = None
    call_id: Optional[str] = None
    room_name: Optional[str] = None
    jid: Optional[str] = None
    message_id: Optional[str] = None
    uuid: Optional[str] = None


class EnrichedEvent(BaseModel):
    """Extended event with full evidence trail."""
    id: str = Field(default_factory=lambda: str(_uuid.uuid4())[:8])
    # Core event fields (same as LogEvent)
    timestamp: str
    event_type: EventType
    raw_line: str = ""
    metadata: dict = {}
    # Evidence fields
    event_category: str = "OTHER"
    source_file: Optional[str] = None
    line_number: Optional[int] = None
    raw_line_masked: Optional[str] = None
    raw_line_hash: Optional[str] = None
    matched_pattern_name: Optional[str] = None
    severity: str = "info"  # info, warning, error, critical
    explanation: Optional[str] = None
    related_identifiers: Optional[RelatedIdentifiers] = None
    is_inferred: bool = False
    inference_reason: Optional[str] = None


class EvidenceLine(BaseModel):
    """A single piece of evidence supporting a classification."""
    evidence_id: str = Field(default_factory=lambda: str(_uuid.uuid4())[:8])
    event_id: str = ""
    importance: str = "medium"  # critical, high, medium, low
    timestamp: str = ""
    event_type: str = ""
    source_file: Optional[str] = None
    line_number: Optional[int] = None
    matched_pattern: Optional[str] = None
    explanation: str = ""
    raw_line_masked: Optional[str] = None
    category: str = "OTHER"


# ── Canonical State Enums (Phase 4) ─────────────────────────

class PnState(str, Enum):
    RECEIVED = "RECEIVED"
    INFERRED = "INFERRED"
    NOT_FOUND = "NOT_FOUND"
    OUTGOING = "N/A (Outgoing Call)"
    UNKNOWN = "UNKNOWN"


class UiState(str, Enum):
    SHOWN = "SHOWN"
    NOT_SHOWN = "NOT_SHOWN"
    UNKNOWN = "UNKNOWN"


class TokenState(str, Enum):
    READY = "READY"
    MISSING = "MISSING"
    DELAYED = "DELAYED"
    UNKNOWN = "UNKNOWN"


class XmppState(str, Enum):
    CONNECTED = "CONNECTED"
    DISCONNECTED = "DISCONNECTED"
    TIMEOUT = "TIMEOUT"
    RECONNECTING = "RECONNECTING"
    UNKNOWN = "UNKNOWN"


class SignalingState(str, Enum):
    STARTED = "STARTED"
    RINGING_SENT = "RINGING_SENT"
    INITIATE_RECEIVED = "INITIATE_RECEIVED"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"


class IceState(str, Enum):
    NOT_STARTED = "NOT_STARTED"
    CHECKING = "CHECKING"
    CONNECTED = "CONNECTED"
    FAILED = "FAILED"
    DISCONNECTED = "DISCONNECTED"
    UNKNOWN = "UNKNOWN"


class MediaState(str, Enum):
    ESTABLISHED = "ESTABLISHED"
    NOT_ESTABLISHED = "NOT_ESTABLISHED"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"


class CrashState(str, Enum):
    CRASH_DETECTED = "CRASH_DETECTED"
    NO_CRASH = "NO_CRASH"
    UNKNOWN = "UNKNOWN"


class NetworkState(str, Enum):
    STABLE = "STABLE"
    CHANGED = "CHANGED"
    SOCKET_FAILURE = "SOCKET_FAILURE"
    DNS_FAILURE = "DNS_FAILURE"
    UNKNOWN = "UNKNOWN"


class TerminationState(str, Enum):
    USER_CANCEL = "USER_CANCEL"
    REMOTE_CANCEL = "REMOTE_CANCEL"
    TIMEOUT = "TIMEOUT"
    MISSED = "MISSED"
    UNREACHABLE = "UNREACHABLE"
    UNKNOWN = "UNKNOWN"


class CanonicalAnalysisState(BaseModel):
    """Single source-of-truth state for an analysis."""
    analysis_id: str = Field(default_factory=lambda: str(_uuid.uuid4())[:12])
    platform: str = "unknown"
    time_range: Optional[dict] = None
    identifiers: Optional[RelatedIdentifiers] = None
    # Phase states
    pn_state: PnState = PnState.UNKNOWN
    ui_state: UiState = UiState.UNKNOWN
    token_state: TokenState = TokenState.UNKNOWN
    xmpp_state: XmppState = XmppState.UNKNOWN
    signaling_state: SignalingState = SignalingState.UNKNOWN
    ice_state: IceState = IceState.UNKNOWN
    media_state: MediaState = MediaState.UNKNOWN
    crash_state: CrashState = CrashState.UNKNOWN
    network_state: NetworkState = NetworkState.UNKNOWN
    termination_state: TerminationState = TerminationState.UNKNOWN
    # Evidence tracking
    evidence_map: dict = {}  # state_field → list of event_ids
    missing_evidence: list[str] = []
    conflicting_evidence: list[str] = []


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
    event_count: int = 0
    time_range: Optional[str] = None
    pn_status: Optional[str] = None
    pn_timestamp: Optional[str] = None         # T0 — PN arrival time (ISO)
    token_status: Optional[str] = None
    xmpp_status: Optional[str] = None
    ice_status: Optional[str] = None
    final_state: Optional[str] = None
    structured_report: Optional[str] = None
    secondary_issues: list[str] = []
    # B Client (log owner) and A Client (remote party)
    caller_msisdn: Optional[str] = None      # B client - log owner
    callee_msisdn: Optional[str] = None      # A client - remote party
    call_direction: Optional[str] = None     # "outgoing" | "incoming"
    call_resume_count: int = 0               # Number of resume events during call
    # Phase 5-7: Consistency, Confidence, Actions
    consistency: Optional["ConsistencyResult"] = None
    confidence: Optional["ConfidenceBreakdown"] = None
    action_items: list["ActionItem"] = []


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
    pn_phase_timings: Optional[dict] = None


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
    # Phase 3+4: Canonical state & evidence
    canonical_state: Optional[CanonicalAnalysisState] = None
    enriched_events: Optional[list[EnrichedEvent]] = None
    evidence_lines: Optional[list[EvidenceLine]] = None
    # PN-moment analysis: phase timings relative to PN receipt (only when pn_status=RECEIVED)
    pn_phase_timings: Optional[dict] = None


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
    is_call_relevant: bool = False  # True only for VoIP call log files
    skip_reason: Optional[str] = None
    detected_platform: Optional[str] = None
    estimated_line_count: int = 0
    # Actual detected values for UI
    detected_txn_ids: list[str] = []
    detected_call_ids: list[str] = []
    detected_room_names: list[str] = []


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
    platform_details: Optional[str] = None

    # Time range
    min_timestamp: Optional[str] = None
    max_timestamp: Optional[str] = None

    # Content counts
    detected_txn_ids_count: int = 0
    detected_call_ids_count: int = 0
    detected_room_names_count: int = 0
    detected_jids_count: int = 0
    # Actual detected values (for single file or combined)
    detected_txn_ids: list[str] = []
    detected_call_ids: list[str] = []

    # Category line counts
    pn_related_lines_count: int = 0
    xmpp_related_lines_count: int = 0
    ice_related_lines_count: int = 0
    crash_related_lines_count: int = 0
    network_related_lines_count: int = 0
    call_related_lines_count: int = 0

    # Warnings
    parse_warnings: list[str] = []
    security_warnings: list[str] = []
    pii_detected: bool = False

    # File details (for zip)
    files: list[FilePreviewInfo] = []

    # Error
    error: Optional[str] = None


# ── Critical Case Models (Task 9) ───────────────────────────

class CriticalCase(BaseModel):
    """A single detected critical issue in a session."""
    case_id: str = Field(default_factory=lambda: str(_uuid.uuid4())[:8])
    classification: str
    severity: str          # critical / high / medium
    confidence: float = 1.0
    timestamp: Optional[str] = None
    source_file: Optional[str] = None
    identifiers: Optional[RelatedIdentifiers] = None
    short_summary: str
    evidence_count: int = 0
    issue_codes: list[str] = []


class CriticalScanResponse(BaseModel):
    """Response for /api/scan-critical."""
    success: bool
    total_sessions: int = 0
    critical_sessions: int = 0
    grouped_by_classification: dict = {}
    top_issues: list[str] = []
    critical_cases: list[CriticalCase] = []
    error: Optional[str] = None


# ── Consistency Checker Models (Phase 5) ────────────────────

class ConflictDetail(BaseModel):
    """A single detected conflict between analysis fields."""
    rule_id: str
    description: str
    field_a: str
    value_a: str
    field_b: str
    value_b: str
    severity: str = "warning"  # error, warning
    resolution: str = ""


class AutoCorrection(BaseModel):
    """An auto-correction applied to resolve a conflict."""
    field: str
    old_value: str
    new_value: str
    reason: str


class ConsistencyResult(BaseModel):
    """Result of consistency check on analysis."""
    is_consistent: bool = True
    detected_conflicts: list[ConflictDetail] = []
    auto_corrected_fields: list[AutoCorrection] = []
    warnings: list[str] = []
    final_safe_classification: Optional[str] = None


# ── Confidence Score Models (Phase 6) ───────────────────────

class ConfidenceBreakdown(BaseModel):
    """Detailed breakdown of confidence score components."""
    total_score: float = 0.0
    evidence_score: float = 0.0
    state_completeness_score: float = 0.0
    consistency_score: float = 0.0
    pattern_match_score: float = 0.0
    context_coverage_score: float = 0.0
    explanation: str = ""
    limiting_factors: list[str] = []


# ── Action Plan Models (Phase 7) ────────────────────────────

class ActionItem(BaseModel):
    """A recommended action for resolving the issue."""
    action_title: str
    who_should_check: str  # Mobile Dev / Backend Dev / Network Team / Support / User
    priority: str = "medium"  # critical / high / medium / low
    explanation: str = ""
    concrete_next_step: str = ""


# ── Session Summary (Phase 9) ──────────────────────────────

class SessionSummary(BaseModel):
    """Short summary of a call session."""
    session_id: str
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    event_count: int = 0
    classification: str = "UNKNOWN_FAILURE"
    severity: str = "medium"
    confidence: float = 0.0
    identifiers: Optional[RelatedIdentifiers] = None
    is_critical: bool = False


class FullScanResponse(BaseModel):
    """Response for /api/scan-all."""
    success: bool
    detected_call_sessions: int = 0
    sessions: list[SessionSummary] = []
    success_count: int = 0
    failure_count: int = 0
    root_cause_distribution: dict = {}
    error: Optional[str] = None


class DashboardResponse(BaseModel):
    """Response for /api/dashboard."""
    total_analyses: int = 0
    last_7_days_analyses: int = 0
    critical_cases_count: int = 0
    pn_problem_count: int = 0
    xmpp_problem_count: int = 0
    ice_media_problem_count: int = 0
    crash_count: int = 0
    average_confidence: float = 0.0
    recent_analyses: list[HistoryEntry] = []
    top_root_causes: list[dict] = []


# Rebuild forward references
AnalysisResult.model_rebuild()

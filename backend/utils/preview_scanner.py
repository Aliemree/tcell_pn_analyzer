"""
Preview scanner — fast regex-based content scanning for upload preview.
Does NOT do full parsing, only counts patterns for quick overview.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class PreviewScanResult:
    """Result of a fast content scan."""
    # Identifiers
    txn_id_count: int = 0
    call_id_count: int = 0
    room_name_count: int = 0
    jid_count: int = 0

    # Actual identifier values (capped at 20 each for preview)
    txn_ids: list[str] = field(default_factory=list)
    call_ids_list: list[str] = field(default_factory=list)
    room_names_list: list[str] = field(default_factory=list)

    # Category line counts
    pn_lines: int = 0
    xmpp_lines: int = 0
    ice_lines: int = 0
    crash_lines: int = 0
    network_lines: int = 0
    call_lines: int = 0

    # Time range
    min_timestamp: Optional[str] = None
    max_timestamp: Optional[str] = None

    # Call session estimate
    estimated_sessions: int = 0

    # PII
    pii_detected: bool = False
    pii_types: list[str] = field(default_factory=list)

    # Line count
    total_lines: int = 0


# ── Compiled Patterns ──────────────────────────────────────
# ── VoIP PN TxnID detection (ONLY VoIP-related identifiers) ──

# iOS VoIP txnId: only from VCIT/VCU messages — "m": VCIT, "t": <txnId>
# The "m" and "t" fields can appear in any order within the JSON-like line
_IOS_VCIT_RE = re.compile(
    r'"m":\s*(?:VCIT|VCU).*?"t":\s*([A-Za-z0-9][A-Za-z0-9_\-]{3,25})',
    re.IGNORECASE,
)
# Reverse order: "t": <txnId> ... "m": VCIT
_IOS_VCIT_REV_RE = re.compile(
    r'"t":\s*([A-Za-z0-9][A-Za-z0-9_\-]{3,25}).*?"m":\s*(?:VCIT|VCU)',
    re.IGNORECASE,
)
# iOS VoIP PN payload line: [CallModule][VoIP PN] - Remote notification received for P2P - Payload: [..., "t": <txnId>, ...]
_IOS_VOIP_PN_RE = re.compile(
    r'VoIP\s+PN.*?Payload.*?"t":\s*([A-Za-z0-9][A-Za-z0-9_\-]{3,25})',
    re.IGNORECASE,
)

# Android VoIP PN: uses callId (UUID) from VoipPnFetcher
_ANDROID_VOIP_CALLID_RE = re.compile(
    r'VoipPnFetcher\s+(?:new call added to queue|Processing|processing bg incoming call with callId):\s*'
    r'([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})',
    re.IGNORECASE,
)
# Android VoIP PN: incoming call voip pn line (no callId on same line, but marks a VoIP PN event)
_ANDROID_VOIP_PN_RE = re.compile(
    r'incoming\s+call\s+voip\s+pn',
    re.IGNORECASE,
)

# Android VoIP messageId from handleInitiate: "messageId: call_XXXXX-NN" or "messageId: XXXXX-NN"
# This is the XMPP-level call identifier used by BiP P2P calls
_ANDROID_MSGID_RE = re.compile(
    r'handleInitiate.*?messageId:\s*((?:call_)?[A-Za-z0-9]{4,10}-\d{1,4})',
    re.IGNORECASE,
)

_CALL_ID_RE = re.compile(
    r"callId[\s=:]+([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})",
    re.IGNORECASE,
)
_ROOM_RE = re.compile(
    r'(?:bipR|r)oomName[\s"=:]+\s*"?(?:905\d{9})?([A-Za-z0-9_\-]+_call)\b',
    re.IGNORECASE,
)
_JID_RE = re.compile(r"(905\d{9}@tims\.turkcell\.com\.tr)")

# Category patterns (case-insensitive line scan)
_PN_PATTERNS = re.compile(
    r"FCM|VoIP\s*Push|pushRegistry|onMessageReceived|didReceiveIncomingPush|"
    r"BipFcmListenerService|MISSED_CALL_PN|PN_RECEIVED|startFromVoipPN",
    re.IGNORECASE,
)
_XMPP_PATTERNS = re.compile(
    r"XMPP|xmppStream|XmppConnection|xmpp_connect|didAuthenticate|"
    r"XMPPReconnect|xmppStreamDidConnect|XMPP_CONNECTED|XMPP_TIMEOUT",
    re.IGNORECASE,
)
_ICE_PATTERNS = re.compile(
    r"ICE\s+(?:checking|connected|failed|candidate|state)|"
    r"DTLS|WebRTC|IceConnectionState|onIceConnectionChange|"
    r"ICE_CONNECTED|ICE_FAILED|ONICECANDIDATERECEIVED",
    re.IGNORECASE,
)
_CRASH_PATTERNS = re.compile(
    r"ReferenceError|TypeError.*undefined.*hermes|"
    r"FATAL\s+ERROR.*RCTFatal|Unhandled\s+JS\s+Exception|"
    r"SIGABRT|EXC_BAD_ACCESS|JS_CRASH|Thread\s+\d+\s+Crashed",
    re.IGNORECASE,
)
_NETWORK_PATTERNS = re.compile(
    r"\bLTE\b|\b5G\b|\bWiFi\b|WiFi→|networkType|TRANSPORT_EMPTY|"
    r"socket(?:DidDisconnect|_failure)|DNS|reachability|GSM_ACTIVE|"
    r"NetworkInfo|currentRadioAccessTechnology",
    re.IGNORECASE,
)
_CALL_PATTERNS = re.compile(
    r"CALL_INITIATE|CALL_INCOMING|CALL_TERMINATED|CALL_ANSWERED|"
    r"incomingCall|outgoingCall|endCall|CallKit|RINGING|"
    r"ReportNewIncomingCall|CXAnswerCallAction|CALL_MISSED|CALL_UNREACHABLE",
    re.IGNORECASE,
)

# Session boundary heuristic: use unique VoIP entry-point markers only
_SESSION_MARKER = re.compile(
    r"incoming\s+call\s+voip\s+pn|VoIP\s+Push\s+Received|"
    r"new\s+call\s+added\s+to\s+queue",
    re.IGNORECASE,
)

# PII patterns
_PHONE_RE = re.compile(r"905\d{9}")
_EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
_IP_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")

# Timestamp extraction
_TS_ANDROID = re.compile(r"(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\.\d{3})")
_TS_IOS = re.compile(r"(\d{4}/\d{2}/\d{2}\s+\d{2}:\d{2}:\d{2}:\d{3})")


def _normalize_ts(ts: str) -> str:
    """Normalize timestamp for comparison."""
    return ts.replace("/", "-").replace(":", ".", 1).rstrip()


def scan_content(content: str) -> PreviewScanResult:
    """
    Fast scan of log content. Counts patterns without full parsing.
    Designed to be fast on large files (100k+ lines).
    """
    result = PreviewScanResult()

    # ── Identifier counts (unique) ──────────────────────
    txn_ids: set[str] = set()
    _msgid_bases_seen: set[str] = set()  # dedup messageIds by base (e.g. I3lt3)
    call_ids = set(_CALL_ID_RE.findall(content))
    room_names: set[str] = set()
    jids = set(_JID_RE.findall(content))

    # ── Line-by-line scan ──────────────────────────────
    lines = content.split("\n")
    result.total_lines = len(lines)

    # Category counts use sampling on large files (fast approximation).
    # TxnID extraction ALWAYS scans every line — accuracy matters more.
    step = 1 if len(lines) < 50000 else max(1, len(lines) // 50000)

    for i, line in enumerate(lines):
        # ── VoIP TxnID: always scan every line, never sampled ──
        # iOS: VCIT/VCU messages contain the VoIP PN txnId
        m = _IOS_VCIT_RE.search(line)
        if m:
            txn_ids.add(m.group(1))
        else:
            m = _IOS_VCIT_REV_RE.search(line)
            if m:
                txn_ids.add(m.group(1))
            else:
                m = _IOS_VOIP_PN_RE.search(line)
                if m:
                    txn_ids.add(m.group(1))

        # Android: VoipPnFetcher callId is the VoIP PN identifier
        m = _ANDROID_VOIP_CALLID_RE.search(line)
        if m:
            txn_ids.add(m.group(1))

        # Android: handleInitiate messageId (call_XXXXX-NN format)
        m = _ANDROID_MSGID_RE.search(line)
        if m:
            mid = m.group(1)
            # Deduplicate by base: "call_zOL2eMc4-14" → base "call_zOL2eMc4"
            # Same session can have multiple stanzas (I3lt3-9, I3lt3-32, I3lt3-55)
            base = mid.rsplit("-", 1)[0]
            if base not in _msgid_bases_seen:
                _msgid_bases_seen.add(base)
                txn_ids.add(mid)

        # ── Category counts & room names: sampled ─────────
        if i % step != 0:
            continue

        # RoomName: collect per line for dedup
        rm = _ROOM_RE.search(line)
        if rm:
            val = rm.group(1).rstrip(",")
            if len(val) > 3:
                room_names.add(val)

        if _PN_PATTERNS.search(line):
            result.pn_lines += step
        if _XMPP_PATTERNS.search(line):
            result.xmpp_lines += step
        if _ICE_PATTERNS.search(line):
            result.ice_lines += step
        if _CRASH_PATTERNS.search(line):
            result.crash_lines += step
        if _NETWORK_PATTERNS.search(line):
            result.network_lines += step
        if _CALL_PATTERNS.search(line):
            result.call_lines += step

    # ── Identifier counts (finalize) ──────────────────────
    result.txn_id_count = len(txn_ids)
    result.call_id_count = len(call_ids)
    result.room_name_count = len(room_names)
    result.jid_count = len(jids)

    # Store actual values (capped) for UI display
    # Sort so that shorter, cleaner IDs (likely VoIP call TxnIDs) come first
    result.txn_ids = sorted(txn_ids, key=lambda x: (len(x), x))[:20]
    result.call_ids_list = sorted(call_ids)[:20]
    result.room_names_list = sorted(room_names)[:20]

    # ── Session estimate ────────────────────────────────
    session_markers = _SESSION_MARKER.findall(content)
    result.estimated_sessions = max(
        len(call_ids),
        len(session_markers),
        1 if result.call_lines > 0 else 0,
    )

    # ── Timestamp range ─────────────────────────────────
    # Check first and last 5000 chars
    head = content[:5000]
    tail = content[-5000:] if len(content) > 5000 else head

    android_ts_head = _TS_ANDROID.findall(head)
    ios_ts_head = _TS_IOS.findall(head)
    android_ts_tail = _TS_ANDROID.findall(tail)
    ios_ts_tail = _TS_IOS.findall(tail)

    all_head_ts = android_ts_head + ios_ts_head
    all_tail_ts = android_ts_tail + ios_ts_tail

    if all_head_ts:
        result.min_timestamp = all_head_ts[0]
    if all_tail_ts:
        result.max_timestamp = all_tail_ts[-1]

    # ── PII detection ──────────────────────────────────
    pii_sample = content[:20000]
    if _PHONE_RE.search(pii_sample):
        result.pii_detected = True
        result.pii_types.append("phone")
    if _EMAIL_RE.search(pii_sample):
        result.pii_detected = True
        result.pii_types.append("email")
    if _IP_RE.search(pii_sample):
        result.pii_detected = True
        result.pii_types.append("ip")

    return result

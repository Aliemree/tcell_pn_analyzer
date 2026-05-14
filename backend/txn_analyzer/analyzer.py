"""
TXN Analyzer — txnId-driven PN Case Analysis for Turkcell BiP VoIP logs.

Behaviour:
1. Extract ALL log lines containing the given txnId
2. From those lines, extract linked callId / roomName / jid
3. Expand context window ±CONTEXT_SEC around the txnId timestamps
4. Within that window, collect ALL lines referencing txnId OR callId OR roomName OR jid
5. Parse, extract VoIP events, build timeline relative to T0 (PN timestamp)
6. Classify the PN lifecycle
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta
from typing import Optional

from models.schemas import (
    AnalysisResult,
    CallSession,
    Classification,
    EventType,
    LogEvent,
    TimelineEntry,
)
from parser.log_parser import parse_log_content
from event_engine.engine import extract_events
from timeline.builder import build_timeline, get_call_duration
from rule_engine.rules import classify

# ── Config ──────────────────────────────────────────────────
CONTEXT_SEC = 30  # ±30 seconds around txnId events
PRE_PN_CONTEXT_SEC = 120  # Look back 2 minutes for connection state before PN

# ── Timestamp parsing helpers ───────────────────────────────
_TS_FORMATS = [
    "%Y-%m-%d %H:%M:%S.%f",
    "%Y-%m-%d %H:%M:%S",
    "%Y/%m/%d %H:%M:%S:%f",
    "%Y/%m/%d %H:%M:%S",
]

# Regex to grab leading timestamp from a log line
_LINE_TS_RE = re.compile(
    r'^(\d{4}[-/]\d{2}[-/]\d{2}\s+\d{2}:\d{2}:\d{2}[.:]\d{2,3})'
)


def _parse_ts(ts: str) -> Optional[datetime]:
    ts = ts.strip()
    # Normalize YYYY/MM/DD HH:mm:ss:SSS → YYYY-MM-DD HH:mm:ss.SSS
    if len(ts) >= 23 and ts[4] == '/' and ts[7] == '/' and ts[19] == ':':
        ts = ts[:10].replace('/', '-') + ' ' + ts[11:19] + '.' + ts[20:23]
    elif '/' in ts[:10]:
        ts = ts[:10].replace('/', '-') + ts[10:]
    for fmt in _TS_FORMATS:
        try:
            return datetime.strptime(ts, fmt)
        except ValueError:
            continue
    return None


def _extract_line_ts(line: str) -> Optional[datetime]:
    m = _LINE_TS_RE.match(line)
    if m:
        return _parse_ts(m.group(1))
    return None


# ── Identifier extraction from txnId context lines ─────────
_CALLID_RE = re.compile(r'callId[:\s=]+([0-9a-fA-F-]{36})', re.IGNORECASE)
# iOS PN payload uses "cid":"UUID" in JSON
_CID_JSON_RE = re.compile(r'"cid"\s*:\s*"([0-9a-fA-F-]{36})"')
_ROOMNAME_RE = re.compile(r'room(?:Name)?[:\s=]+(\S+?_call\b[,\s]?)', re.IGNORECASE)
# iOS PN payload: "roomName":"..._call" in JSON
_ROOMNAME_JSON_RE = re.compile(r'"roomName"\s*:\s*"([^"]+_call)"', re.IGNORECASE)
_JID_RE = re.compile(r'jid[:\s=]+(\d{12})', re.IGNORECASE)
# Android VoipPnFetcher: txnId IS the callId (UUID format)
_UUID_RE = re.compile(r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$')


def _extract_identifiers(lines: list[str]) -> dict:
    """Extract callId, roomName, jid from txnId-matching lines."""
    ids: dict[str, set[str]] = {"call_ids": set(), "room_names": set(), "jids": set()}
    for line in lines:
        for m in _CALLID_RE.finditer(line):
            ids["call_ids"].add(m.group(1))
        # iOS JSON payload: "cid":"UUID"
        for m in _CID_JSON_RE.finditer(line):
            ids["call_ids"].add(m.group(1))
        for m in _ROOMNAME_RE.finditer(line):
            val = m.group(1).rstrip(',').rstrip()
            ids["room_names"].add(val)
        # iOS JSON payload: "roomName":"..._call"
        for m in _ROOMNAME_JSON_RE.finditer(line):
            ids["room_names"].add(m.group(1))
        for m in _JID_RE.finditer(line):
            ids["jids"].add(m.group(1))
    return ids


# ── PN Detection ────────────────────────────────────────────
_PN_PATTERNS = [
    # Android
    re.compile(r'Remote\s+notification\s+received', re.IGNORECASE),
    re.compile(r'PushHelper\s+handle\s+message', re.IGNORECASE),
    re.compile(r'RemoteNotifHandler\s+handleMessage', re.IGNORECASE),
    re.compile(r'BipFcmListenerService.*onMessageReceived', re.IGNORECASE),
    re.compile(r'VoipPnFetcher', re.IGNORECASE),
    re.compile(r'handleMissedCallNotification', re.IGNORECASE),
    re.compile(r'didReceiveRemoteNotification', re.IGNORECASE),
    # iOS VoIP Push (expanded)
    re.compile(r'VoIP\s+Push\s+Received\s+pushRegistry', re.IGNORECASE),
    re.compile(r'didReceiveIncomingPush(?:With)?', re.IGNORECASE),
    re.compile(r'CallModule.*VoIP\s+PN.*Remote\s+notification\s+received', re.IGNORECASE),
    re.compile(r'appLaunchType\s+set\s+to\s+voipPush', re.IGNORECASE),
    re.compile(r'VOIP.*PayloadHandleBlock.*Push\s+Message\s+Type', re.IGNORECASE),
    re.compile(r'PushKit', re.IGNORECASE),
    re.compile(r'ReportNewIncomingCall', re.IGNORECASE),
    re.compile(r'CallKitProxy.*providerDidBegin', re.IGNORECASE),
    re.compile(r'incoming\s+call\s+voip\s+pn', re.IGNORECASE),
    re.compile(r'aps\s+payload', re.IGNORECASE),
    re.compile(r'CallKit\s+incoming', re.IGNORECASE),
    re.compile(r'startFromVoipPN', re.IGNORECASE),
]


def _find_pn_timestamp(lines: list[str]) -> Optional[datetime]:
    """Find earliest PN-related timestamp from lines."""
    earliest: Optional[datetime] = None
    for line in lines:
        for pat in _PN_PATTERNS:
            if pat.search(line):
                ts = _extract_line_ts(line)
                if ts and (earliest is None or ts < earliest):
                    earliest = ts
                break
    return earliest


# ── Secondary Issues Detection ──────────────────────────────
def _detect_secondary_issues(flow: dict) -> list[str]:
    """Detect ALL issues present in the flow (not just primary)."""
    issues: list[str] = []
    if flow.get("token_delayed"):
        issues.append("Token senkronizasyon gecikmesi — PN geldiğinde token hazır değildi, sonra alındı")
    if flow.get("jingle_timeout"):
        issues.append("Jingle IQ zaman aşımı — P2P session-accept karşı tarafça zamanında onaylanmadı")
    if flow.get("ice_timeout"):
        issues.append("ICE/çağrı kurulum süresi eşik değerini aştı")
    if flow.get("ice_failed") and not flow.get("ice_connected"):
        issues.append("ICE bağlantısı başarısız — peer-to-peer medya yolu kurulamadı")
    if flow.get("xmpp_error"):
        issues.append("XMPP sinyal hatası tespit edildi")
    if flow.get("js_crash"):
        issues.append("JavaScript motor çökmesi (Hermes/RCT)")
    if flow.get("call_missed"):
        issues.append("Çağrı cevaplanmadı (cevapsız/iptal)")
    if not flow.get("media_active") and flow.get("call_answered"):
        issues.append("Çağrı cevaplanmasına rağmen medya kurulamadı")
    if flow.get("token_missing") and not flow.get("token_ready"):
        issues.append("Kimlik doğrulama token'ı hiçbir zaman hazır olmadı")
    return issues


# ── Timeline Priority & Limiting ────────────────────────────
MAX_TIMELINE_EVENTS = 20

_TIMELINE_PRIORITY: dict[EventType, int] = {
    # Errors / critical events (highest priority)
    EventType.JS_CRASH: 1,
    EventType.JINGLE_TIMEOUT: 1,
    EventType.ICE_TIMEOUT: 1,
    EventType.ICE_FAILED: 1,
    EventType.CALL_FAILED: 1,
    EventType.CALL_ERROR: 1,
    # PN
    EventType.PN_RECEIVED: 2,
    EventType.VOIP_PN: 2,
    EventType.VOIP_PN_IOS: 2,
    EventType.CALLKIT_INCOMING: 2,
    EventType.MISSED_CALL_PN: 2,
    # Key milestones
    EventType.CALL_ANSWERED: 3,
    EventType.CALL_TERMINATED: 3,
    EventType.CALL_MISSED: 3,
    EventType.RINGING: 3,
    # Signaling
    EventType.TOKEN_READY: 4,
    EventType.TOKEN_MISSING: 4,
    EventType.XMPP_CONNECTED: 4,
    EventType.XMPP_ERROR: 4,
    EventType.XMPP_TIMEOUT: 4,
    # Media path
    EventType.ICE_CONNECTED: 5,
    EventType.ICE_CHECKING: 5,
    EventType.MEDIA_ESTABLISHED: 5,
    EventType.MEDIA_FLOWING: 5,
    EventType.P2P_ESTABLISHED: 5,
    # Conference
    EventType.CONFERENCE_JOINED: 6,
    EventType.CONFERENCE_WILL_JOIN: 6,
    # SDP
    EventType.OFFER_SENT: 7,
    EventType.ANSWER_RECEIVED: 7,
    EventType.OFFER_RECEIVED: 7,
    EventType.OFFER_ANSWERED: 7,
    # Network/connection state (important for pre-PN context)
    EventType.NETWORK_INFO: 4,
    EventType.TRANSPORT_EMPTY: 3,
    # App lifecycle
    EventType.APP_WAKE: 8,
    EventType.APP_LAUNCH: 8,
    EventType.WAKE_LOCK: 8,
}


def _limit_timeline(timeline: list[TimelineEntry]) -> list[TimelineEntry]:
    """Keep max MAX_TIMELINE_EVENTS most important events, preserving chronological order."""
    if len(timeline) <= MAX_TIMELINE_EVENTS:
        return timeline

    # Score each entry: lower priority number = more important
    scored = []
    for i, entry in enumerate(timeline):
        try:
            etype = EventType(entry.event_type) if isinstance(entry.event_type, str) else entry.event_type
        except ValueError:
            etype = None
        prio = _TIMELINE_PRIORITY.get(etype, 99)
        scored.append((prio, i, entry))

    # Sort by priority (ascending = more important first), take top N
    scored.sort(key=lambda x: (x[0], x[1]))
    kept = scored[:MAX_TIMELINE_EVENTS]

    # Restore chronological order
    kept.sort(key=lambda x: x[1])
    return [e for _, _, e in kept]


# ── Flow Status Detection ──────────────────────────────────
def _detect_flow_status(events: list[LogEvent]) -> dict:
    """Detect status of each VoIP phase from events, with event correlation."""
    types = {ev.event_type for ev in events}

    # --- Direct PN detection ---
    pn_received = bool(types & {
        EventType.PN_RECEIVED, EventType.VOIP_PN, EventType.MISSED_CALL_PN,
        EventType.VOIP_PN_IOS, EventType.CALLKIT_INCOMING,
    })

    app_wake = bool(types & {EventType.APP_WAKE, EventType.APP_LAUNCH, EventType.WAKE_LOCK})

    token_ready = EventType.TOKEN_READY in types
    token_missing = EventType.TOKEN_MISSING in types

    xmpp_connected = EventType.XMPP_CONNECTED in types
    xmpp_error = bool(types & {EventType.XMPP_ERROR, EventType.XMPP_TIMEOUT})

    ice_connected = bool(types & {EventType.ICE_CONNECTED, EventType.P2P_ESTABLISHED})
    ice_failed = EventType.ICE_FAILED in types
    ice_checking = EventType.ICE_CHECKING in types
    ice_timeout = EventType.ICE_TIMEOUT in types

    media_active = bool(types & {
        EventType.MEDIA_ESTABLISHED, EventType.P2P_ESTABLISHED, EventType.MEDIA_FLOWING
    })

    ringing = EventType.RINGING in types
    call_answered = EventType.CALL_ANSWERED in types
    call_terminated = EventType.CALL_TERMINATED in types
    call_missed = EventType.CALL_MISSED in types
    conference_joined = bool(types & {EventType.CONFERENCE_JOINED, EventType.CONFERENCE_WILL_JOIN})
    call_initiate = EventType.CALL_INITIATE in types

    # Jingle / JS crash
    jingle_timeout = EventType.JINGLE_TIMEOUT in types
    js_crash = EventType.JS_CRASH in types

    # SDP signaling
    sdp_answer = bool(types & {EventType.ANSWER_RECEIVED, EventType.OFFER_ANSWERED})
    sdp_offer = bool(types & {EventType.OFFER_SENT, EventType.OFFER_RECEIVED})

    # --- EVENT CORRELATION: Infer PN from downstream events ---
    # Require at least 2 corroborating downstream signals to infer PN.
    # A single downstream event is not sufficient — could be from another session.
    downstream_signals = sum([
        xmpp_connected,
        sdp_answer or sdp_offer,
        ice_checking or ice_connected,
        media_active,
        ringing,
        conference_joined,
        call_answered,
        call_initiate,
    ])
    if not pn_received and downstream_signals >= 2:
        pn_received = True  # Inferred from 2+ corroborating downstream events

    # --- TOKEN DELAY: token was missing initially but arrived later ---
    token_delayed = token_missing and token_ready

    return {
        "pn_received": pn_received,
        "app_wake": app_wake,
        "token_ready": token_ready,
        "token_missing": token_missing,
        "token_delayed": token_delayed,
        "xmpp_connected": xmpp_connected,
        "xmpp_error": xmpp_error,
        "ice_connected": ice_connected,
        "ice_failed": ice_failed,
        "ice_checking": ice_checking,
        "ice_timeout": ice_timeout,
        "media_active": media_active,
        "ringing": ringing,
        "call_answered": call_answered,
        "call_terminated": call_terminated,
        "call_missed": call_missed,
        "conference_joined": conference_joined,
        "call_initiate": call_initiate,
        "jingle_timeout": jingle_timeout,
        "js_crash": js_crash,
        "sdp_answer": sdp_answer,
        "sdp_offer": sdp_offer,
    }


# ── TXN-specific Classification ────────────────────────────
def _classify_txn(flow: dict, session: CallSession) -> tuple[str, str]:
    """
    Timeline-based correlation classification.
    Evaluates the DEEPEST point of failure in the VoIP pipeline:
      PN → App Wake → Token → XMPP → RINGING → JOIN → ANSWER → ICE → MEDIA
    Returns (classification_value, root_cause).
    """

    # ═══ 1. PN NOT RECEIVED — true PN failure ═══
    if not flow["pn_received"]:
        return "PN_FAILURE", (
            "Bu txnId için cihaza push notification (PN) ulaşmadı. "
            "Gelen çağrı/mesaj cihaza iletilemedi. "
            "PN altyapısını (FCM/APNs), cihaz token'ını ve sunucu tarafı iletimi kontrol edin."
        )

    # ═══ From here, PN was received (direct or inferred) ═══

    # ═══ 2. JS CRASH / CLIENT CRASH (highest priority error) ═══
    if flow["js_crash"]:
        parts = [
            "PN başarıyla iletildi ve çağrı akışı başladı."
        ]
        if flow["jingle_timeout"]:
            parts.append("P2P sinyalleşme sırasında Jingle IQ zaman aşımı oluştu.")
        parts.append(
            "JavaScript motorunda ölümcül bir çökme (Hermes'te ReferenceError) WebRTC yığınını sonlandırdı. "
            "Çağrı devam edemedi. Bu bir istemci tarafı SDK hatasıdır."
        )
        if flow["ice_timeout"]:
            parts.append("ICE/çağrı kurulum süresi eşik değerini aştı.")
        return "CLIENT_CRASH", " ".join(parts)

    # ═══ 3. MEDIA FAILURE (Jingle timeout, ICE timeout, no media) ═══
    if flow["jingle_timeout"] and not flow["media_active"]:
        parts = [
            "PN başarıyla iletildi."
        ]
        if flow["xmpp_connected"]:
            parts.append("XMPP sinyalleşme bağlantısı kuruldu.")
        if flow["conference_joined"]:
            parts.append("Konferansa katılım sağlandı.")
        if flow["call_answered"]:
            parts.append("Kullanıcı çağrıyı cevapladı.")
        parts.append(
            "Ancak Jingle IQ zaman aşımı oluştu — P2P session-accept "
            "karşı tarafça zamanında onaylanmadı."
        )
        if flow["ice_timeout"]:
            parts.append("ICE/çağrı kurulum süresi eşik değerini aştı.")
        parts.append("Çağrı sonlanmadan önce medya kurulamadı.")
        return "MEDIA_FAILURE", " ".join(parts)

    if flow["ice_timeout"] and not flow["media_active"]:
        parts = [
            "PN başarıyla iletildi. Sinyalleşme tamamlandı."
        ]
        if flow["call_answered"]:
            parts.append("Kullanıcı çağrıyı cevapladı.")
        parts.append(
            "ICE bağlantısı zaman aşımına uğradı veya kurulum süresi eşik değerini aştı. "
            "Medya kurulamadı. TURN/STUN yapılandırmasını ve ağ koşullarını kontrol edin."
        )
        return "MEDIA_FAILURE", " ".join(parts)

    if flow["ice_failed"] and not flow["media_active"]:
        parts = [
            "PN başarıyla iletildi."
        ]
        if flow["xmpp_connected"]:
            parts.append("XMPP sinyalleşme bağlantısı kuruldu.")
        parts.append(
            "ICE bağlantısı başarısız oldu — peer-to-peer medya yolu kurulamadı. "
            "TURN/STUN yapılandırmasını, NAT geçişini ve güvenlik duvarı kurallarını kontrol edin."
        )
        return "MEDIA_FAILURE", " ".join(parts)

    # ═══ 4. TOKEN DELAY (token was missing initially → arrived later) ═══
    if flow["token_delayed"]:
        if flow["media_active"]:
            return "TOKEN_DELAY", (
                "PN alındı. Token başlangıçta hazır değildi (race condition) ancak sonra alındı. "
                "Token hazır olana kadar RINGING gecikti. "
                "Token gecikmesine rağmen çağrı sonunda medya kurularak tamamlandı."
            )
        elif flow["ringing"]:
            return "TOKEN_DELAY", (
                "PN alındı. Token senkronizasyon gecikmesi tespit edildi — "
                "PN geldiğinde token hazır değildi ancak RINGING öncesi alındı. "
                "Çağrı akışı devam etti ancak çalma gecikmesi yaşanmış olabilir."
            )

    # ═══ 5. TOKEN FAILURE (token never arrived) ═══
    if flow["token_missing"] and not flow["token_ready"]:
        return "TOKEN_RACE_CONDITION", (
            "Push notification geldi ancak kimlik doğrulama token'ı hazır değildi. "
            "PN iletimi ile token başlatma arasında race condition oluştu. "
            "Uygulama sinyal sunucusuna zamanında kimlik doğrulayamadı."
        )

    # ═══ 6. XMPP FAILURE (explicit error) ═══
    if flow["xmpp_error"] and not flow["xmpp_connected"]:
        return "NETWORK_ISSUE", (
            "PN alındı ancak XMPP sinyalleşme bağlantısı başarısız oldu. "
            "Soket zaman aşımı veya DNS çözümleme hatası. "
            "Cihaz sinyal sunucusuna ulaşamadı."
        )

    # ═══ 6b. XMPP CONNECTING BUT NEVER COMPLETED (silent stall) ═══
    # PN received, app up, token ready, XMPP was attempted but neither
    # connected nor produced an explicit error — silent network timeout.
    if (
        not flow["xmpp_connected"]
        and not flow["xmpp_error"]
        and flow["app_wake"]
        and flow["token_ready"]
    ):
        xmpp_attempted = any(
            ev.event_type == EventType.XMPP_CONNECTING for ev in session.events
        )
        if xmpp_attempted:
            return "NETWORK_ISSUE", (
                "PN alındı. Uygulama uyandı ve token hazır oldu. "
                "XMPP bağlantısı başlatıldı ancak tamamlanamadı — ağ gecikmesi, "
                "sessiz zaman aşımı veya sinyal sunucusuna erişim sorunu. "
                "Çağrı sinyalleşmesi başlamadan durdu."
            )

    # ═══ 7. CALL MISSED (rang but not answered) ═══
    if flow["call_missed"] or (flow["ringing"] and not flow["call_answered"] and not flow["media_active"] and flow["call_terminated"]):
        return "USER_NO_ANSWER", (
            "PN alındı. Çağrı çaldı ancak cevaplanmadı. Kullanıcı telefonu açmadı "
            "veya arayan cevaptan önce iptal etti. Çağrı cevapsız durumunda sonlandı."
        )

    # ═══ 8. SUCCESS ═══
    if flow["media_active"]:
        return "SUCCESS", (
            "Çağrı başarıyla tamamlandı. Push notification alındı, "
            "sinyalleşme kuruldu, medya aktı. Normal çağrı yaşam döngüsü."
        )

    # ═══ 9. PARTIAL SUCCESS (answered but no media) ═══
    if flow["call_answered"] and not flow["media_active"] and flow["call_terminated"]:
        parts = ["PN alındı. Kullanıcı çağrıyı cevapladı."]
        if flow["xmpp_connected"]:
            parts.append("XMPP sinyalleşme bağlantısı kuruldu.")
        if flow["conference_joined"]:
            parts.append("Konferansa katılım sağlandı.")
        if flow["sdp_answer"]:
            parts.append("SDP cevabı gönderildi.")
        if not flow["ice_connected"]:
            parts.append("Ancak ICE bağlantısı kurulamadı.")
        parts.append("Çağrı sonlanmadan önce medya kurulamadı.")
        return "MEDIA_FAILURE", " ".join(parts)

    # ═══ 10. Fallback to standard classifier ═══
    std_classification, std_root_cause = classify(session)
    return std_classification.value, std_root_cause


# ── Summary Generator ───────────────────────────────────────
def _generate_summary(
    txn_id: str,
    flow: dict,
    classification: str,
    root_cause: str,
    secondary_issues: list[str],
) -> str:
    """Generate concise, layered technical summary in Turkish."""
    parts: list[str] = []

    # Layer 1: Primary classification
    if not flow["pn_received"]:
        parts.append(f"[{classification}] txnId '{txn_id}' için PN cihaza ulaşmadı.")
    else:
        pn_how = "doğrudan" if flow.get("_pn_direct", True) else "downstream olaylardan çıkarılarak"
        parts.append(f"[{classification}] PN alındı ({pn_how}).")

        if classification == "CLIENT_CRASH":
            parts.append("Çağrı akışı başladı ancak ölümcül JS motor çökmesi WebRTC yığınını sonlandırdı.")
        elif classification == "MEDIA_FAILURE":
            answered = "Çağrı cevaplandı. " if flow.get("call_answered") else ""
            parts.append(f"{answered}Sinyalleşme tamamlandı ancak medya kurulumu başarısız oldu.")
        elif classification == "TOKEN_DELAY":
            parts.append("PN geldiğinde token hazır değildi, sonra alındı — RINGING gecikti.")
        elif classification == "TOKEN_RACE_CONDITION":
            parts.append("Token hiçbir zaman hazır olmadı — race condition çağrı kurulumunu engelledi.")
        elif classification in ("NETWORK_ISSUE", "NETWORK_FAILURE", "XMPP_FAILURE"):
            parts.append("XMPP sinyalleşme başarısız — cihaz sinyal sunucusuna ulaşamadı.")
        elif classification == "USER_NO_ANSWER" or classification == "CALL_MISSED":
            parts.append("Çağrı çaldı ancak cevaplanmadı.")
        elif classification in ("SUCCESS", "CALL_SUCCESS", "NORMAL_USER_TERMINATION"):
            parts.append("Çağrı yaşam döngüsü normal şekilde tamamlandı.")
        elif classification == "ICE_FAILURE":
            parts.append("ICE bağlantısı başarısız — peer-to-peer medya yolu kurulamadı.")
        else:
            parts.append(f"Sınıflandırma: {classification}.")

    # Layer 2: Secondary issues
    extras = [iss for iss in secondary_issues if classification.lower() not in iss.lower()]
    if extras:
        parts.append("Ek sorunlar: " + "; ".join(extras) + ".")

    return " ".join(parts)


# ── Main Analysis Function ──────────────────────────────────
def analyze_by_txn(
    content: str,
    txn_id: str,
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
) -> dict:
    """
    Analyze a log file focused on a specific txnId.

    Returns a dict with:
    - txn_id, pn_status, flow, timeline, classification, root_cause, summary
    - call_id, room_name (if found)
    - analysis_result (standard AnalysisResult for frontend compatibility)
    """
    all_lines = content.splitlines()

    # ── Step 1: Find all lines containing txnId ──
    txn_re = re.compile(re.escape(txn_id))
    txn_lines: list[str] = []
    txn_line_indices: list[int] = []
    for i, line in enumerate(all_lines):
        if txn_re.search(line):
            txn_lines.append(line)
            txn_line_indices.append(i)

    if not txn_lines:
        return {
            "found": False,
            "txn_id": txn_id,
            "error": f"txnId '{txn_id}' not found in log content.",
        }

    # ── Step 2: Extract linked identifiers ──
    identifiers = _extract_identifiers(txn_lines)
    call_ids = identifiers["call_ids"]
    room_names = identifiers["room_names"]
    jids = identifiers["jids"]

    # Android VoipPnFetcher: txnId itself IS the callId (UUID format)
    if _UUID_RE.match(txn_id) and txn_id not in call_ids:
        call_ids.add(txn_id)

    # Also search nearby lines (±10 around txn_lines) for identifiers
    # This catches callId/roomName on adjacent log lines
    nearby_lines: list[str] = []
    for idx in txn_line_indices:
        start = max(0, idx - 10)
        end = min(len(all_lines), idx + 11)
        nearby_lines.extend(all_lines[start:end])
    if nearby_lines:
        nearby_ids = _extract_identifiers(nearby_lines)
        call_ids.update(nearby_ids["call_ids"])
        room_names.update(nearby_ids["room_names"])
        jids.update(nearby_ids["jids"])

    # ── Step 3: Determine time window ──
    txn_timestamps = []
    for line in txn_lines:
        ts = _extract_line_ts(line)
        if ts:
            txn_timestamps.append(ts)

    context_lines: list[str] = []

    if not txn_timestamps:
        # No parseable timestamps — use line-based context
        min_idx = max(0, min(txn_line_indices) - 200)
        max_idx = min(len(all_lines), max(txn_line_indices) + 200)
        context_lines = all_lines[min_idx:max_idx]
    else:
        t_min = min(txn_timestamps) - timedelta(seconds=CONTEXT_SEC)
        t_max = max(txn_timestamps) + timedelta(seconds=CONTEXT_SEC)

        # Apply user-supplied time bounds
        if start_time:
            user_start = _parse_ts(start_time)
            if user_start:
                t_min = max(t_min, user_start)
        if end_time:
            user_end = _parse_ts(end_time)
            if user_end:
                t_max = min(t_max, user_end)

        # ── Step 4: Collect context lines ──
        # Build search patterns for all linked identifiers
        search_patterns: list[re.Pattern] = [txn_re]
        for cid in call_ids:
            search_patterns.append(re.compile(re.escape(cid)))
        for rn in room_names:
            search_patterns.append(re.compile(re.escape(rn)))

        # VoIP-relevant tags for context window inclusion
        _VOIP_TAG_RE = re.compile(
            r'P2PCallManager|JitsiConference|VoipPnFetcher|BipFcmListener|'
            r'XmppConnection|TimsXMPP|CallAnalytics|CallHistory|CallSetupTime|'
            r'PushHelper|RemoteNotifHandler|OfflineMessage|'
            r'oniceconnectionstatechange|handleMediaEstablished|'
            r'Peer to peer|createAnswer|addIceCandidate|'
            r'handleInitiate|acceptCall|handleTerminate|'
            r'NetworkUtil|TelephonyInfo|InCallService|'
            r'conference will join|conference joined|'
            r'Remote notification received|didReceiveRemoteNotification|'
            r'CallModule|CallKitProxy|CallKitIntegration|'
            r'VoIP Push Received|pushRegistry|didReceiveIncomingPush|'
            r'appLaunchType.*voipPush|PayloadHandleBlock|'
            r'CXAnswerCallAction|ReportNewIncomingCall|'
            r'JingleSessionPC|StropheErrorHandler|Jingle IQ|'
            r'ReferenceError|hermes|RCTFatalException|'
            r'xmppStreamDidAuthenticate|xmppStreamDidConnect|'
            r'Call setup time|threshold|'
            r'conferenceWillJoin|conferenceJoined|'
            r'setLocalDescriptionOnSuccess|PC state is now|'
            r'StateMachine.*Call State|StateMachine.*Call Event',
            re.IGNORECASE,
        )

        # Connection/network state patterns — captured in wider pre-PN window
        _CONNECTIVITY_RE = re.compile(
            r'MessagingPresenter\s+onConnectionState|'
            r'SmackAndroidBip\s+ConnectivityChange|'
            r'VoIPSDK.*\[app:net-info\]|'
            r'MessagingPresenter\s+onLoginSuccess|'
            r'MessagingPresenter\s+initAndRegisterConnection',
            re.IGNORECASE,
        )

        # Use wider window for pre-PN connectivity context
        t_pre_pn = t_min - timedelta(seconds=PRE_PN_CONTEXT_SEC - CONTEXT_SEC)

        for line in all_lines:
            ts = _extract_line_ts(line)
            if ts and t_min <= ts <= t_max:
                # Inside time window — only include if it matches an identifier
                # OR is a VoIP-relevant log line (not random noise)
                if any(p.search(line) for p in search_patterns):
                    context_lines.append(line)
                elif _VOIP_TAG_RE.search(line):
                    context_lines.append(line)
                elif _CONNECTIVITY_RE.search(line):
                    context_lines.append(line)
            elif ts and t_pre_pn <= ts < t_min:
                # Pre-PN wider window — only connectivity/network state events
                if _CONNECTIVITY_RE.search(line):
                    context_lines.append(line)
            elif any(p.search(line) for p in search_patterns):
                # Outside time window but matches txnId/callId directly
                context_lines.append(line)

    # ── Step 5: Re-extract identifiers from full context ──
    # Context lines may contain callId/roomName on lines that don't have txnId
    if context_lines:
        ctx_ids = _extract_identifiers(context_lines)
        call_ids.update(ctx_ids["call_ids"])
        room_names.update(ctx_ids["room_names"])
        jids.update(ctx_ids["jids"])
        # Remove txnId itself from call_ids if it was added as UUID but also
        # a real callId was found (prefer the real one)
        if _UUID_RE.match(txn_id) and len(call_ids) > 1:
            call_ids.discard(txn_id)

    # ── Step 6: Parse context → events ──
    context_content = "\n".join(context_lines)
    platform, parsed_lines = parse_log_content(context_content)

    if not parsed_lines:
        return {
            "found": True,
            "txn_id": txn_id,
            "txn_lines_count": len(txn_lines),
            "call_ids": list(call_ids),
            "error": "Found txnId lines but could not parse log content.",
        }

    events = extract_events(parsed_lines)

    if not events:
        return {
            "found": True,
            "txn_id": txn_id,
            "txn_lines_count": len(txn_lines),
            "call_ids": list(call_ids),
            "parsed_lines_count": len(parsed_lines),
            "error": "No VoIP events extracted from txnId context.",
        }

    # ── Step 6: Build session ──
    session = CallSession(
        session_id=f"txn:{txn_id}",
        call_id=next(iter(call_ids), None),
        room_name=next(iter(room_names), None),
        events=sorted(events, key=lambda e: e.timestamp),
        platform=platform,
    )

    # ── Step 7: PN Detection ──
    pn_ts = _find_pn_timestamp(txn_lines)
    if pn_ts is None:
        # Also check expanded context lines for PN patterns
        pn_ts = _find_pn_timestamp(context_lines)
    if pn_ts is None:
        # Also check all context events
        for ev in session.events:
            if ev.event_type in (
                EventType.PN_RECEIVED, EventType.VOIP_PN, EventType.MISSED_CALL_PN,
                EventType.VOIP_PN_IOS, EventType.CALLKIT_INCOMING,
            ):
                pn_ts = _parse_ts(ev.timestamp)
                break

    pn_status = "RECEIVED" if pn_ts else "NOT_RECEIVED"

    # If flow detection inferred PN from downstream events, reflect that
    # even if we couldn't find a specific PN timestamp
    flow = _detect_flow_status(session.events)
    if flow["pn_received"] and pn_status == "NOT_RECEIVED":
        pn_status = "INFERRED"
        # Use the earliest event timestamp as proxy T0
        if session.events:
            pn_ts = _parse_ts(session.events[0].timestamp)

    # Detect outgoing calls: no PN events but CALL_INITIATE present
    if pn_status == "NOT_RECEIVED" and flow.get("call_initiate"):
        pn_status = "N/A (Outgoing Call)"

    # ── Step 8: Build timeline relative to T0 ──
    timeline = build_timeline(session)

    # If we have a PN timestamp (T0), recompute deltas relative to it
    if pn_ts:
        for entry in timeline:
            entry_ts = _parse_ts(entry.timestamp)
            if entry_ts:
                entry.delta_ms = int((entry_ts - pn_ts).total_seconds() * 1000)

    # Deduplicate timeline entries (same event_type + same delta within 10ms)
    seen: set[str] = set()
    deduped_timeline: list[TimelineEntry] = []
    for entry in timeline:
        key = f"{entry.event_type}:{(entry.delta_ms or 0) // 10}"
        if key not in seen:
            seen.add(key)
            deduped_timeline.append(entry)
    timeline = deduped_timeline

    # Limit timeline to MAX_TIMELINE_EVENTS most important events
    timeline = _limit_timeline(timeline)

    # ── Step 9: Flow detection + classification ──
    flow = _detect_flow_status(session.events)

    # CRITICAL: Sync flow["pn_received"] with the independently-detected pn_status.
    # _find_pn_timestamp() does raw-text matching; event extraction can miss the PN
    # event if the specific log format wasn't recognized by the event engine.
    # Raw-text match is more reliable for PN detection — trust it over event absence.
    if pn_status in ("RECEIVED", "INFERRED"):
        flow["pn_received"] = True

    classification_val, root_cause = _classify_txn(flow, session)
    duration = get_call_duration(session)

    # ── Step 9b: Secondary issues ──
    secondary_issues = _detect_secondary_issues(flow)

    # Track whether PN was directly detected for summary
    flow["_pn_direct"] = pn_status == "RECEIVED"

    summary = _generate_summary(txn_id, flow, classification_val, root_cause, secondary_issues)

    # ── Step 10: Build compatible AnalysisResult ──
    classification_map = {
        "PN_FAILURE": Classification.PN_FAILURE,
        "TOKEN_RACE_CONDITION": Classification.RACE_CONDITION,
        "TOKEN_DELAY": Classification.TOKEN_DELAY,
        "NETWORK_ISSUE": Classification.NETWORK_FAILURE,
        "MEDIA_FAILURE": Classification.MEDIA_FAILURE,
        "CLIENT_CRASH": Classification.CLIENT_CRASH,
        "USER_NO_ANSWER": Classification.CALL_MISSED_CLASSIFICATION,
        "SUCCESS": Classification.CALL_SUCCESS,
    }
    enum_classification = classification_map.get(classification_val)
    if enum_classification is None:
        try:
            enum_classification = Classification(classification_val)
        except ValueError:
            enum_classification = Classification.UNKNOWN_FAILURE

    result = AnalysisResult(
        call_id=session.call_id,
        room_name=session.room_name,
        classification=enum_classification,
        root_cause=root_cause,
        timeline=timeline,
        explanation=summary,
        platform=platform,
        call_duration_sec=duration,
        event_count=len(session.events),
        pn_status=pn_status,
        token_status="DELAYED_THEN_READY" if flow["token_delayed"] else (
            "MISSING" if flow["token_missing"] and not flow["token_ready"] else (
                "READY" if flow["token_ready"] else "UNKNOWN"
            )
        ),
        xmpp_status="CONNECTED" if flow["xmpp_connected"] else (
            "FAILED" if flow["xmpp_error"] else "UNKNOWN"
        ),
        ice_status="CONNECTED" if flow["ice_connected"] else (
            "FAILED" if flow["ice_failed"] else "UNKNOWN"
        ),
        final_state=classification_val,
        structured_report=None,
        secondary_issues=secondary_issues,
    )

    return {
        "found": True,
        "txn_id": txn_id,
        "pn_status": pn_status,
        "pn_timestamp": pn_ts.isoformat() if pn_ts else None,
        "call_ids": list(call_ids),
        "room_names": list(room_names),
        "jids": list(jids),
        "flow": {
            "app_wake": flow["app_wake"],
            "token": "DELAYED_THEN_READY" if flow["token_delayed"] else (
                "READY" if flow["token_ready"] else ("MISSING" if flow["token_missing"] else "UNKNOWN")
            ),
            "xmpp": "CONNECTED" if flow["xmpp_connected"] else ("FAILED" if flow["xmpp_error"] else "UNKNOWN"),
            "ice": "CONNECTED" if flow["ice_connected"] else (
                "TIMEOUT" if flow["ice_timeout"] else (
                    "FAILED" if flow["ice_failed"] else (
                        "CHECKING" if flow["ice_checking"] else "UNKNOWN"
                    )
                )
            ),
            "media": "ACTIVE" if flow["media_active"] else "NOT_ACTIVE",
            "ringing": flow["ringing"],
            "call_answered": flow.get("call_answered", False),
            "conference_joined": flow.get("conference_joined", False),
            "jingle_timeout": flow.get("jingle_timeout", False),
            "js_crash": flow.get("js_crash", False),
            "call_terminated": flow["call_terminated"],
            "call_missed": flow["call_missed"],
        },
        "classification": enum_classification.value,
        "root_cause": root_cause,
        "summary": summary,
        "context_lines_count": len(context_lines),
        "total_events": len(session.events),
        "secondary_issues": secondary_issues,
        "analysis_result": result,
        "_context_content": context_content,  # For caller/callee extraction in main.py
    }

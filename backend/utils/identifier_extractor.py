"""
Identifier Extractor — pulls txnId, callId, roomName, jid, UUID from log lines.

Used during event extraction to associate each event with related identifiers.
"""

from __future__ import annotations

import re
from typing import Optional

from pydantic import BaseModel


class RelatedIdentifiers(BaseModel):
    """Identifiers found in a log line or event context."""
    txn_id: Optional[str] = None
    call_id: Optional[str] = None
    room_name: Optional[str] = None
    jid: Optional[str] = None
    message_id: Optional[str] = None
    uuid: Optional[str] = None


# ── Regex patterns ───────────────────────────────────────────

# txnId: "txnid: TdmQ0JXa-5" or "txnId: VASRPRT3VVzy-6509660"
# Must start with letter/digit, min 3 chars — filters out txnId:{} and txnId=,
_TXNID_RE = re.compile(r'(?:txnid[=:\s]+)([A-Za-z0-9][A-Za-z0-9_\-]{2,25})', re.IGNORECASE)

# iOS VoIP txnId in JSON payload: "t": 0iN37-149 (within VCIT/VCU messages)
_IOS_VOIP_TXN_RE = re.compile(
    r'"m":\s*(?:VCIT|VCU).*?"t":\s*([A-Za-z0-9][A-Za-z0-9_\-]{2,25})',
    re.IGNORECASE,
)

# callId: synthetic UUID format "callId: 00000000-0000-4000-8000-000000000000"
_CALLID_RE = re.compile(
    r'(?:callId|callInternalId|call_id|for\s+callId)[=:\s]+\s*'
    r'([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})',
    re.IGNORECASE
)

# roomName: "roomName= 90XXXXXXXXXX_abcdef..." or "bipRoomName="
_ROOMNAME_RE = re.compile(
    r'(?:roomName|bipRoomName|room|name)[=:\s]+\s*(\S*_call\S*|\S+_[0-9a-f]{6,}\S*)',
    re.IGNORECASE
)

# jid: synthetic shape "905XXXXXXXXX@example.invalid"
_JID_RE = re.compile(r'(905\d{9}@[a-z0-9\.\-]+)', re.IGNORECASE)

# messageId
_MSGID_RE = re.compile(r'(?:messageId|message_id)[=:\s]+\s*(\S+)', re.IGNORECASE)

# Generic UUID (v4)
_UUID_RE = re.compile(r'([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})', re.IGNORECASE)


def extract_identifiers(text: str) -> RelatedIdentifiers:
    """
    Extract all identifiers from a single log line or text block.
    Returns RelatedIdentifiers with any found values.
    """
    result = RelatedIdentifiers()

    m = _TXNID_RE.search(text)
    if m:
        result.txn_id = m.group(1)
    else:
        # Try iOS VoIP txnId format ("t": value within VCIT/VCU messages)
        m = _IOS_VOIP_TXN_RE.search(text)
        if m:
            result.txn_id = m.group(1)

    m = _CALLID_RE.search(text)
    if m:
        result.call_id = m.group(1)

    m = _ROOMNAME_RE.search(text)
    if m:
        result.room_name = m.group(1)

    m = _JID_RE.search(text)
    if m:
        result.jid = m.group(1)

    m = _MSGID_RE.search(text)
    if m:
        result.message_id = m.group(1)

    # UUID (only if callId not already found — avoid duplicate)
    if not result.call_id:
        m = _UUID_RE.search(text)
        if m:
            result.uuid = m.group(1)

    return result


def has_any_identifier(ids: RelatedIdentifiers) -> bool:
    """Check if at least one identifier was found."""
    return any([ids.txn_id, ids.call_id, ids.room_name, ids.jid, ids.message_id, ids.uuid])

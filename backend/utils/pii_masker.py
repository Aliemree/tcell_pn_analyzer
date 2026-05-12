"""
PII Masker — deterministic masking of personally identifiable information.

Same value always produces the same mask within an analysis session.
This ensures log lines can be safely displayed while maintaining traceability.
"""

from __future__ import annotations

import hashlib
import re
from typing import Optional


# PII patterns (order matters — phone first to catch jid-embedded phones)
_PHONE_RE = re.compile(r"905\d{9}")
_JID_RE = re.compile(r"(905\d{9})@\S+")
_IOS_OPTIONAL_RE = re.compile(r'Optional\("?(905\d{9})"?\)')
_CALLID_RE = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_ROOMNAME_RE = re.compile(r"(905\d{9}_[0-9a-f]{8}[0-9a-f\-]*)")
_IP_RE = re.compile(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b")
_TOKEN_RE = re.compile(r"(token[=:\s]+)(\S{20,})", re.IGNORECASE)
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Z|a-z]{2,}\b")


class MaskMap:
    """Maintains consistent PII → mask mappings within an analysis session."""

    def __init__(self) -> None:
        self._phone_map: dict[str, str] = {}
        self._callid_map: dict[str, str] = {}
        self._room_map: dict[str, str] = {}
        self._ip_map: dict[str, str] = {}
        self._email_map: dict[str, str] = {}

    def _get_or_assign(self, value: str, map_dict: dict[str, str], prefix: str) -> str:
        if value not in map_dict:
            map_dict[value] = f"{prefix}_{len(map_dict) + 1:03d}"
        return map_dict[value]

    def mask_phone(self, phone: str) -> str:
        return self._get_or_assign(phone, self._phone_map, "USER")

    def mask_callid(self, callid: str) -> str:
        return self._get_or_assign(callid, self._callid_map, "CALL")

    def mask_room(self, room: str) -> str:
        return self._get_or_assign(room, self._room_map, "ROOM")

    def mask_ip(self, ip: str) -> str:
        return self._get_or_assign(ip, self._ip_map, "IP")

    def mask_email(self, email: str) -> str:
        return self._get_or_assign(email, self._email_map, "EMAIL")


def mask_line(raw_line: str, mask_map: MaskMap) -> str:
    """
    Mask all PII in a raw log line using the given MaskMap for consistency.
    Order: phones (including jid-embedded) → callIds → rooms → IPs → tokens → emails
    """
    result = raw_line

    # 1. iOS Optional("905...") wrapper
    for m in _IOS_OPTIONAL_RE.finditer(result):
        phone = m.group(1)
        masked = mask_map.mask_phone(phone)
        result = result.replace(m.group(0), f'Optional("{masked}")')

    # 2. JID-embedded phones (before standalone phone)
    for m in _JID_RE.finditer(result):
        phone = m.group(1)
        masked = mask_map.mask_phone(phone)
        result = result.replace(phone, masked)

    # 3. Standalone phones
    for m in _PHONE_RE.finditer(result):
        phone = m.group(0)
        if phone not in mask_map._phone_map:
            masked = mask_map.mask_phone(phone)
        else:
            masked = mask_map._phone_map[phone]
        result = result.replace(phone, masked)

    # 4. Room names (contain phone + hash)
    for m in _ROOMNAME_RE.finditer(result):
        room = m.group(1)
        masked = mask_map.mask_room(room)
        result = result.replace(room, masked)

    # 5. Call IDs (UUIDs)
    for m in _CALLID_RE.finditer(result):
        callid = m.group(0)
        masked = mask_map.mask_callid(callid)
        result = result.replace(callid, masked)

    # 6. IP addresses
    for m in _IP_RE.finditer(result):
        ip = m.group(0)
        masked = mask_map.mask_ip(ip)
        result = result.replace(ip, masked)

    # 7. Tokens (long strings after token= or token:)
    result = _TOKEN_RE.sub(lambda mt: f"{mt.group(1)}TOKEN_***", result)

    # 8. Emails
    for m in _EMAIL_RE.finditer(result):
        email = m.group(0)
        # Skip if it's a jid (already masked)
        if "@tims." in email or "USER_" in email:
            continue
        masked = mask_map.mask_email(email)
        result = result.replace(email, masked)

    return result


def hash_line(raw_line: str) -> str:
    """SHA-256 hash of raw line for debug traceability (irreversible)."""
    return hashlib.sha256(raw_line.encode("utf-8", errors="replace")).hexdigest()[:16]

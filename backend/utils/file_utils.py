"""
File utility functions — type detection, encoding, sanitization, null/corrupt check.
"""

from __future__ import annotations

import os
import re
import unicodedata
from typing import Optional


# ── File Type Detection ─────────────────────────────────────
SUPPORTED_TEXT_EXTENSIONS = {".txt", ".log"}
ZIP_EXTENSION = ".zip"


def detect_file_type(filename: str, content_bytes: Optional[bytes] = None) -> str:
    """
    Detect file type from filename and optionally content.
    Returns: "txt", "log", "zip", "unsupported"
    """
    _, ext = os.path.splitext(filename.lower())

    if ext == ZIP_EXTENSION:
        return "zip"
    if ext in SUPPORTED_TEXT_EXTENSIONS:
        return ext.lstrip(".")

    # If extension is unknown but content looks like text
    if content_bytes and not is_null_or_corrupt(content_bytes):
        try:
            content_bytes[:1024].decode("utf-8")
            return "txt"
        except UnicodeDecodeError:
            pass

    return "unsupported"


# ── Encoding Detection ──────────────────────────────────────
def detect_encoding(content_bytes: bytes) -> str:
    """
    Simple encoding detection. Tries UTF-8 first, fallback to latin-1.
    Returns the detected encoding name.
    """
    if not content_bytes:
        return "utf-8"

    # Check for BOM
    if content_bytes[:3] == b"\xef\xbb\xbf":
        return "utf-8-sig"
    if content_bytes[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return "utf-16"

    try:
        content_bytes.decode("utf-8")
        return "utf-8"
    except UnicodeDecodeError:
        return "latin-1"


def decode_content(content_bytes: bytes) -> str:
    """Decode bytes to string using detected encoding."""
    encoding = detect_encoding(content_bytes)
    return content_bytes.decode(encoding)


# ── Line Count ──────────────────────────────────────────────
def estimate_line_count(content: str) -> int:
    """Estimate line count without splitting the entire string."""
    if not content:
        return 0
    return content.count("\n") + (0 if content.endswith("\n") else 1)


# ── Filename Sanitization ──────────────────────────────────
_UNSAFE_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def sanitize_filename(name: str) -> str:
    """
    Sanitize a filename: remove unsafe characters, normalize unicode,
    strip path components.
    """
    if not name:
        return "unnamed"

    # Take only the basename (no directory traversal)
    name = os.path.basename(name)

    # Normalize unicode
    name = unicodedata.normalize("NFKC", name)

    # Remove unsafe characters
    name = _UNSAFE_CHARS.sub("_", name)

    # Strip leading/trailing dots and spaces
    name = name.strip(". ")

    # Limit length
    if len(name) > 200:
        base, ext = os.path.splitext(name)
        name = base[:200 - len(ext)] + ext

    return name or "unnamed"


# ── Null / Corrupt Detection ───────────────────────────────
def is_null_or_corrupt(content_bytes: bytes) -> bool:
    """
    Check if file content is null bytes, binary garbage, or effectively empty.

    Returns True if:
    - Empty bytes
    - All null bytes (\\x00)
    - >90% non-printable characters in first 1024 bytes
    - Decodes to empty/whitespace-only string
    """
    if not content_bytes:
        return True

    # All null bytes
    if content_bytes == b"\x00" * len(content_bytes):
        return True

    # Check first 1024 bytes for non-printable content ratio
    sample = content_bytes[:1024]
    non_printable = sum(
        1 for b in sample
        if b < 0x09 or (0x0E <= b <= 0x1F and b != 0x1B) or b == 0x7F
    )
    if len(sample) > 0 and non_printable / len(sample) > 0.90:
        return True

    # Decodes to empty
    try:
        text = content_bytes.decode("utf-8")
        if not text.strip():
            return True
    except UnicodeDecodeError:
        try:
            text = content_bytes.decode("latin-1")
            if not text.strip():
                return True
        except UnicodeDecodeError:
            return True

    return False

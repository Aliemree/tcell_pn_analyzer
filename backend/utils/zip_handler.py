"""
Secure ZIP handler with zip-slip protection, file filtering, and size limits.
"""

from __future__ import annotations

import io
import os
import re
import zipfile
from dataclasses import dataclass, field
from typing import Optional


# ── Constants ───────────────────────────────────────────────
MAX_FILE_SIZE_BYTES = 50 * 1024 * 1024  # 50 MB per extracted file
MAX_TOTAL_SIZE_BYTES = 200 * 1024 * 1024  # 200 MB total extracted
SUPPORTED_EXTENSIONS = {".txt", ".log"}
IGNORED_PREFIXES = ("__MACOSX", ".", "__pycache__")
IGNORED_FILES = {".DS_Store", "Thumbs.db", "desktop.ini"}


@dataclass
class ExtractedFile:
    """Represents a single file extracted from a ZIP archive."""
    filename: str
    content: str
    size: int
    is_supported: bool
    skip_reason: Optional[str] = None


@dataclass
class ZipExtractionResult:
    """Result of ZIP extraction with metadata."""
    files: list[ExtractedFile] = field(default_factory=list)
    total_files_in_zip: int = 0
    supported_count: int = 0
    ignored_count: int = 0
    corrupted_count: int = 0
    warnings: list[str] = field(default_factory=list)


def _sanitize_filename(name: str) -> str:
    """Remove path traversal components and normalize filename."""
    # Strip leading slashes and normalize
    name = name.replace("\\", "/")
    # Remove any path traversal
    parts = name.split("/")
    safe_parts = [p for p in parts if p and p != ".." and p != "."]
    return "/".join(safe_parts)


def _is_ignored(name: str) -> bool:
    """Check if a file should be ignored based on name/path."""
    basename = os.path.basename(name)

    # Ignored exact filenames
    if basename in IGNORED_FILES:
        return True

    # Ignored prefixes (directory or file)
    for part in name.split("/"):
        if any(part.startswith(prefix) for prefix in IGNORED_PREFIXES):
            return True

    return False


def _is_supported_extension(name: str) -> bool:
    """Check if file has a supported extension."""
    _, ext = os.path.splitext(name.lower())
    return ext in SUPPORTED_EXTENSIONS


def _is_null_or_corrupt(data: bytes) -> bool:
    """Check if file content is null bytes or binary garbage."""
    if not data:
        return True

    # All null bytes
    if data == b"\x00" * len(data):
        return True

    # Check first 1024 bytes for non-printable content
    sample = data[:1024]
    non_printable = sum(
        1 for b in sample
        if b < 0x09 or (0x0E <= b <= 0x1F and b != 0x1B) or b == 0x7F
    )
    if len(sample) > 0 and non_printable / len(sample) > 0.90:
        return True

    return False


def extract_zip_safe(data: bytes) -> ZipExtractionResult:
    """
    Safely extract log files from a ZIP archive.

    Security features:
    - Zip-slip protection (path traversal prevention)
    - Size limits per file and total
    - Extension whitelist
    - Null/corrupt file detection
    - __MACOSX, hidden file, and system file filtering
    """
    result = ZipExtractionResult()

    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        result.warnings.append("Invalid ZIP file. The file may be corrupted.")
        return result
    except Exception as e:
        result.warnings.append(f"ZIP file could not be opened: {str(e)}")
        return result

    with zf:
        entries = [info for info in zf.infolist() if not info.is_dir()]
        result.total_files_in_zip = len(entries)
        total_extracted_size = 0

        for info in entries:
            safe_name = _sanitize_filename(info.filename)

            if not safe_name:
                result.ignored_count += 1
                continue

            # Zip-slip protection: ensure path doesn't escape
            if ".." in safe_name or safe_name.startswith("/"):
                result.ignored_count += 1
                result.warnings.append(
                    f"Security: '{info.filename}' contains path traversal and was skipped."
                )
                continue

            # Ignored files/directories
            if _is_ignored(safe_name):
                result.ignored_count += 1
                continue

            # Extension check
            if not _is_supported_extension(safe_name):
                result.ignored_count += 1
                result.files.append(ExtractedFile(
                    filename=safe_name,
                    content="",
                    size=info.file_size,
                    is_supported=False,
                    skip_reason="unsupported_extension",
                ))
                continue

            # Size limit per file
            if info.file_size > MAX_FILE_SIZE_BYTES:
                result.ignored_count += 1
                result.warnings.append(
                    f"'{safe_name}' is too large ({info.file_size // (1024*1024)}MB) and was skipped."
                )
                result.files.append(ExtractedFile(
                    filename=safe_name,
                    content="",
                    size=info.file_size,
                    is_supported=False,
                    skip_reason="too_large",
                ))
                continue

            # Total size limit
            total_extracted_size += info.file_size
            if total_extracted_size > MAX_TOTAL_SIZE_BYTES:
                result.warnings.append(
                    "Total extracted size exceeded 200MB; remaining files will be skipped."
                )
                break

            # Read and decode
            try:
                raw = zf.read(info.filename)
            except Exception as e:
                result.corrupted_count += 1
                result.warnings.append(f"'{safe_name}' could not be read: {str(e)}")
                result.files.append(ExtractedFile(
                    filename=safe_name,
                    content="",
                    size=info.file_size,
                    is_supported=False,
                    skip_reason="read_error",
                ))
                continue

            # Null/corrupt check
            if _is_null_or_corrupt(raw):
                result.corrupted_count += 1
                result.warnings.append(
                    f"'{safe_name}' is corrupted or contains empty data and was skipped."
                )
                result.files.append(ExtractedFile(
                    filename=safe_name,
                    content="",
                    size=len(raw),
                    is_supported=False,
                    skip_reason="corrupt",
                ))
                continue

            # Decode
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                try:
                    text = raw.decode("latin-1")
                except UnicodeDecodeError:
                    result.corrupted_count += 1
                    result.warnings.append(
                        f"'{safe_name}' character encoding could not be resolved and was skipped."
                    )
                    continue

            if not text.strip():
                result.ignored_count += 1
                result.warnings.append(f"'{safe_name}' is empty and was skipped.")
                continue

            result.supported_count += 1
            result.files.append(ExtractedFile(
                filename=safe_name,
                content=text,
                size=len(raw),
                is_supported=True,
            ))

    return result


def get_supported_files(extraction: ZipExtractionResult) -> list[tuple[str, str]]:
    """
    Get (filename, content) tuples for supported files only.
    Compatible with the old extract_from_zip() return format.
    """
    return [
        (f.filename, f.content)
        for f in extraction.files
        if f.is_supported
    ]

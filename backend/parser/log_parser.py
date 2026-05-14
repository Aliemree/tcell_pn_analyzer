"""
Unified log parser – detects platform and delegates to the correct parser.
Also handles ZIP extraction.
"""

from __future__ import annotations

import io
import re
import zipfile
from typing import Optional

from parser.android_parser import ParsedLine, parse_android_log
from parser.ios_parser import parse_ios_log
from utils.platform_detector import detect_platform_detailed


def detect_platform(content: str, filename: Optional[str] = None) -> str:
    """
    Heuristic platform detection based on log content and optional filename.
    Returns "android" or "ios" (string, backward compatible).
    """
    result = detect_platform_detailed(content, filename=filename)
    # Map to simple string for backward compatibility
    if result.platform.value in ("android", "ios"):
        return result.platform.value
    return "android"  # default fallback


def extract_from_zip(data: bytes) -> list[tuple[str, str]]:
    """
    Extract log files from ZIP.
    Returns list of (filename, content) tuples.
    Only processes ApplicationLogs and AndroidAppLogs files (main VoIP log files).
    """
    # Allowed filename patterns (case-insensitive base name check)
    _ALLOWED_BASENAMES = ("applicationlogs", "androidapplogs")

    results: list[tuple[str, str]] = []
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        for name in zf.namelist():
            lower = name.lower()
            basename = lower.rsplit("/", 1)[-1]  # handle paths inside zip

            # Only process ApplicationLogs*.txt or AndroidAppLogs*.txt
            if not basename.endswith(".txt"):
                continue
            if name.startswith("__MACOSX") or name.startswith("."):
                continue

            # Check if the file is one of the allowed log types
            stem = basename.replace(".txt", "")
            is_allowed = any(stem.startswith(allowed) for allowed in _ALLOWED_BASENAMES)
            if not is_allowed:
                continue

            raw = zf.read(name)
            # Try UTF-8, fallback to latin-1
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                text = raw.decode("latin-1")
            if text.strip():
                results.append((name, text))
    return results


def parse_log_content(content: str, platform: Optional[str] = None, source_file: str = "") -> tuple[str, list[ParsedLine]]:
    """
    Parse raw log content.
    Returns (detected_platform, parsed_lines).
    Tries platform-specific parser first, falls back to the other if results are poor.
    BiP logs use the same slash-timestamp format for both iOS and Android.
    """
    if platform is None:
        platform = detect_platform(content)

    if platform == "ios":
        parsed = parse_ios_log(content, source_file=source_file)
        # Check quality: if most lines have empty timestamps, try android parser
        # (BiP iOS logs use YYYY/MM/DD HH:mm:ss:SSS format handled by android parser)
        if parsed:
            empty_ts_count = sum(1 for p in parsed if not p.timestamp)
            if empty_ts_count > len(parsed) * 0.5:
                android_parsed = parse_android_log(content, source_file=source_file)
                android_empty = sum(1 for p in android_parsed if not p.timestamp)
                if android_empty < empty_ts_count:
                    return platform, android_parsed
        return platform, parsed
    else:
        return platform, parse_android_log(content, source_file=source_file)

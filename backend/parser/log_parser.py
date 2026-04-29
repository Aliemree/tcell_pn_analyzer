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


def detect_platform(content: str) -> str:
    """Heuristic platform detection based on log content."""
    android_signals = [
        "Logcat", "AndroidRuntime", "ActivityManager",
        "FirebaseMessaging", "GCM", "FCM",
        "JitsiMeetSDK", "org.jitsi",
        "D/", "I/", "W/", "E/",
        "AndroidAppLogs",
    ]
    ios_signals = [
        "CallKit", "PushKit", "VoIPPush",
        "CXProvider", "PKPushRegistry",
        "UIApplication", "AppDelegate",
        ".swift", "NSLog",
    ]

    android_score = sum(1 for s in android_signals if s in content[:5000])
    ios_score = sum(1 for s in ios_signals if s in content[:5000])

    if android_score > ios_score:
        return "android"
    elif ios_score > android_score:
        return "ios"
    return "android"  # default


def extract_from_zip(data: bytes) -> list[tuple[str, str]]:
    """
    Extract log files from ZIP.
    Returns list of (filename, content) tuples.
    """
    results: list[tuple[str, str]] = []
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        for name in zf.namelist():
            lower = name.lower()
            # Only process text/log files, skip directories and hidden files
            if (
                lower.endswith((".txt", ".log", ".csv"))
                and not name.startswith("__MACOSX")
                and not name.startswith(".")
            ):
                raw = zf.read(name)
                # Try UTF-8, fallback to latin-1
                try:
                    text = raw.decode("utf-8")
                except UnicodeDecodeError:
                    text = raw.decode("latin-1")
                if text.strip():
                    results.append((name, text))
    return results


def parse_log_content(content: str, platform: Optional[str] = None) -> tuple[str, list[ParsedLine]]:
    """
    Parse raw log content.
    Returns (detected_platform, parsed_lines).
    Tries platform-specific parser first, falls back to the other if results are poor.
    BiP logs use the same slash-timestamp format for both iOS and Android.
    """
    if platform is None:
        platform = detect_platform(content)

    if platform == "ios":
        parsed = parse_ios_log(content)
        # Check quality: if most lines have empty timestamps, try android parser
        # (BiP iOS logs use YYYY/MM/DD HH:mm:ss:SSS format handled by android parser)
        if parsed:
            empty_ts_count = sum(1 for p in parsed if not p.timestamp)
            if empty_ts_count > len(parsed) * 0.5:
                android_parsed = parse_android_log(content)
                android_empty = sum(1 for p in android_parsed if not p.timestamp)
                if android_empty < empty_ts_count:
                    return platform, android_parsed
        return platform, parsed
    else:
        return platform, parse_android_log(content)

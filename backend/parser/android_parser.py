"""
Android log parser – extracts structured lines from Android VoIP logs.

Handles common Android log formats:
  - Logcat:  06-15 14:23:45.123  1234  5678 D Tag: message
  - App:     2024-06-15 14:23:45.123 [INFO] Component: message
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional


@dataclass
class ParsedLine:
    timestamp: str
    level: str
    tag: str
    message: str
    raw: str
    line_number: int = 0
    source_file: str = ""


# Logcat format: MM-DD HH:MM:SS.mmm  PID  TID LEVEL Tag: message
_LOGCAT_RE = re.compile(
    r"^(\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\.\d{3})"  # timestamp
    r"\s+\d+\s+\d+"                                   # pid tid
    r"\s+([VDIWEF])"                                   # level
    r"\s+(.+?):\s+"                                    # tag
    r"(.+)$"                                           # message
)

# Turkcell iOS format: YYYY/MM/DD HH:mm:ss:SSS  [Tag]: message  or  [Tag][Sub] - message
_SLASH_TS_RE = re.compile(
    r"^(\d{4}/\d{2}/\d{2}\s+\d{2}:\d{2}:\d{2}:\d{3})"  # timestamp with : millis
    r"\s+"                                                 # whitespace
    r"(\[.+?\](?:\[.+?\])*)"                              # one or more [bracket tags]
    r"[\s:\-]+"                                            # separator (: or - or space)
    r"(.+)$"                                               # message
)

# Slash timestamp simple: YYYY/MM/DD HH:mm:ss:SSS message (no tag brackets)
_SLASH_SIMPLE_RE = re.compile(
    r"^(\d{4}/\d{2}/\d{2}\s+\d{2}:\d{2}:\d{2}:\d{3})"  # timestamp
    r"\s+(.+)$"                                            # message
)

# BiP Android format: YYYY-MM-DD HH:MM:SS.mmm LEVEL Tag message (no brackets, no colon)
_BIP_ANDROID_RE = re.compile(
    r"^(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\.\d{3})"  # timestamp
    r"\s+(INFO|ERROR|WARNING|DEBUG|WARN|VERBOSE)"          # level (no brackets)
    r"\s+(\S+)"                                            # tag (single word)
    r"\s+(.+)$"                                            # message
)

# App-level format: YYYY-MM-DD HH:MM:SS.mmm [LEVEL] Tag: message
_APP_RE = re.compile(
    r"^(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}[.\d]*)"  # timestamp
    r"\s+\[(\w+)\]"                                       # level
    r"\s+(.+?):\s+"                                        # tag
    r"(.+)$"                                               # message
)

# Simple timestamp line:  HH:MM:SS message  or  YYYY-MM-DD HH:MM:SS message
_SIMPLE_TS_RE = re.compile(
    r"^(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}[\.\d]*|\d{2}:\d{2}:\d{2}[\.\d]*)"
    r"\s+(.+)$"
)

# ISO timestamp
_ISO_TS_RE = re.compile(
    r"^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[\.\d]*Z?)"
    r"\s+(.+)$"
)


def parse_android_line(line: str) -> Optional[ParsedLine]:
    """Parse a single Android log line into structured components."""
    line = line.strip()
    if not line:
        return None

    # Try logcat format first
    m = _LOGCAT_RE.match(line)
    if m:
        return ParsedLine(
            timestamp=m.group(1),
            level=m.group(2),
            tag=m.group(3).strip(),
            message=m.group(4).strip(),
            raw=line,
        )

    # Try slash timestamp with bracket tags: YYYY/MM/DD HH:mm:ss:SSS [Tag]: message
    m = _SLASH_TS_RE.match(line)
    if m:
        # Normalize timestamp: replace last : with . for millis
        ts_raw = m.group(1)
        ts_norm = ts_raw[:19].replace('/', '-') + '.' + ts_raw[20:23]
        tag_raw = m.group(2).strip()  # e.g. "[CallModule][StateMachine]"
        # Clean tag: remove outer brackets for readability
        tag_clean = tag_raw.replace('][', '.').strip('[]')
        return ParsedLine(
            timestamp=ts_norm,
            level="I",
            tag=tag_clean,
            message=m.group(3).strip(),
            raw=line,
        )

    # Try slash timestamp simple: YYYY/MM/DD HH:mm:ss:SSS message
    m = _SLASH_SIMPLE_RE.match(line)
    if m:
        ts_raw = m.group(1)
        ts_norm = ts_raw[:19].replace('/', '-') + '.' + ts_raw[20:23]
        return ParsedLine(
            timestamp=ts_norm,
            level="I",
            tag="GENERIC",
            message=m.group(2).strip(),
            raw=line,
        )

    # Try BiP Android format: YYYY-MM-DD HH:mm:ss.SSS INFO Tag message
    m = _BIP_ANDROID_RE.match(line)
    if m:
        level_map = {"INFO": "I", "ERROR": "E", "WARNING": "W", "WARN": "W",
                      "DEBUG": "D", "VERBOSE": "V"}
        return ParsedLine(
            timestamp=m.group(1),
            level=level_map.get(m.group(2).upper(), "I"),
            tag=m.group(3).strip(),
            message=m.group(4).strip(),
            raw=line,
        )

    # Try app-level format
    m = _APP_RE.match(line)
    if m:
        return ParsedLine(
            timestamp=m.group(1),
            level=m.group(2),
            tag=m.group(3).strip(),
            message=m.group(4).strip(),
            raw=line,
        )

    # Try ISO timestamp
    m = _ISO_TS_RE.match(line)
    if m:
        return ParsedLine(
            timestamp=m.group(1),
            level="I",
            tag="GENERIC",
            message=m.group(2).strip(),
            raw=line,
        )

    # Try simple timestamp
    m = _SIMPLE_TS_RE.match(line)
    if m:
        return ParsedLine(
            timestamp=m.group(1),
            level="I",
            tag="GENERIC",
            message=m.group(2).strip(),
            raw=line,
        )

    # Unstructured – still keep it for keyword search
    return ParsedLine(
        timestamp="",
        level="U",
        tag="UNKNOWN",
        message=line,
        raw=line,
    )


def parse_android_log(content: str, source_file: str = "") -> list[ParsedLine]:
    """Parse full Android log content into structured lines."""
    results: list[ParsedLine] = []
    for line_num, line in enumerate(content.splitlines(), start=1):
        parsed = parse_android_line(line)
        if parsed is not None:
            parsed.line_number = line_num
            parsed.source_file = source_file
            results.append(parsed)
    return results

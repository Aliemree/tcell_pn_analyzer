"""
iOS log parser – extracts structured lines from iOS VoIP / CallKit logs.

Handles common iOS log formats:
  - os_log / Console:  2024-06-15 14:23:45.123456+0300  AppName[1234:5678]  message
  - NSLog style:       2024-06-15 14:23:45.123 AppName[1234:5678] message
"""

from __future__ import annotations

import re
from typing import Optional

from parser.android_parser import ParsedLine  # reuse same data class


# os_log / Console.app format
_OSLOG_RE = re.compile(
    r"^(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\.\d+[+\-]\d{4})"  # timestamp with tz
    r"\s+(\S+)"                                                      # process name
    r"\[[\d:]+\]"                                                    # pid:tid
    r"\s+(.+)$"                                                      # message
)

# NSLog style
_NSLOG_RE = re.compile(
    r"^(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}[\.\d]*)"  # timestamp
    r"\s+(\S+)"                                             # app/tag
    r"\[[\d:]+\]"                                           # pid:tid
    r"\s+(.+)$"                                             # message
)

# Xcode console style: timestamp  tag  message
_XCODE_RE = re.compile(
    r"^(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}[\.\d]*)"
    r"\s+\[(\w+)\]\s+"
    r"(.+)$"
)


def parse_ios_line(line: str) -> Optional[ParsedLine]:
    """Parse a single iOS log line."""
    line = line.strip()
    if not line:
        return None

    m = _OSLOG_RE.match(line)
    if m:
        return ParsedLine(
            timestamp=m.group(1),
            level="I",
            tag=m.group(2),
            message=m.group(3).strip(),
            raw=line,
        )

    m = _NSLOG_RE.match(line)
    if m:
        return ParsedLine(
            timestamp=m.group(1),
            level="I",
            tag=m.group(2),
            message=m.group(3).strip(),
            raw=line,
        )

    m = _XCODE_RE.match(line)
    if m:
        return ParsedLine(
            timestamp=m.group(1),
            level="I",
            tag=m.group(2),
            message=m.group(3).strip(),
            raw=line,
        )

    # Fallback
    return ParsedLine(
        timestamp="",
        level="U",
        tag="UNKNOWN",
        message=line,
        raw=line,
    )


def parse_ios_log(content: str, source_file: str = "") -> list[ParsedLine]:
    """Parse full iOS log content."""
    results: list[ParsedLine] = []
    for line_num, line in enumerate(content.splitlines(), start=1):
        parsed = parse_ios_line(line)
        if parsed is not None:
            parsed.line_number = line_num
            parsed.source_file = source_file
            results.append(parsed)
    return results

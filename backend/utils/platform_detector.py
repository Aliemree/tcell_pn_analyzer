"""
Platform detection — identifies Android vs iOS from log content and filename.
Extends the original detect_platform() in parser/log_parser.py.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class Platform(str, Enum):
    ANDROID = "android"
    IOS = "ios"
    MIXED = "mixed"
    UNKNOWN = "unknown"


@dataclass
class PlatformDetectionResult:
    platform: Platform
    confidence: int  # 0-100
    matched_indicators: list[str] = field(default_factory=list)
    reason: str = ""


# ── Indicator Definitions ──────────────────────────────────
# (pattern, weight) — higher weight = stronger signal

_ANDROID_INDICATORS: list[tuple[str, int]] = [
    # Filename-based (strongest)
    ("AndroidAppLogs", 40),
    # Tag/class patterns
    ("BipFcmListenerService", 15),
    ("XmppConnectionManager", 10),
    ("P2PCallManager", 10),
    ("JitsiViewModel", 8),
    ("FirebaseMessaging", 10),
    ("BipApplication", 10),
    # Log format patterns
    ("ActivityManager", 5),
    ("AndroidRuntime", 8),
    # Android-specific tags
    ("onMessageReceived", 6),
    ("showIncomingCallNotification", 8),
]

_IOS_INDICATORS: list[tuple[str, int]] = [
    # Filename-based (strongest)
    ("ApplicationLogs", 40),
    # Tag/class patterns
    ("[CallModule]", 15),
    ("[StateMachine]", 12),
    ("[CallKitIntegration]", 12),
    ("[CallKitProxy]", 10),
    ("[AppStateManager]", 8),
    # VoIP Push / CallKit
    ("pushRegistry", 10),
    ("didReceiveIncomingPush", 10),
    ("ReportNewIncomingCall", 10),
    ("CXAnswerCallAction", 8),
    ("VoIP Push Received", 12),
    # iOS log format: YYYY/MM/DD with colon millis separator
    ("startFromVoipPN", 10),
]

# Timestamp format heuristics (checked with regex on first 3000 chars)
_ANDROID_TS_RE = re.compile(r"\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\.\d{3}")
_IOS_TS_RE = re.compile(r"\d{4}/\d{2}/\d{2}\s+\d{2}:\d{2}:\d{2}:\d{3}")


def detect_platform_detailed(
    content: str,
    filename: Optional[str] = None,
) -> PlatformDetectionResult:
    """
    Detailed platform detection with confidence scoring.

    Uses filename (strongest signal), content indicators, and timestamp format
    to determine Android vs iOS.
    """
    android_score = 0
    ios_score = 0
    matched: list[str] = []

    # Scan area: first 10000 chars for indicators, first 3000 for timestamps
    scan_content = content[:10000]
    ts_content = content[:3000]

    # ── Filename signals ────────────────────────────────
    if filename:
        for indicator, weight in _ANDROID_INDICATORS:
            if indicator in filename:
                android_score += weight
                matched.append(f"filename:{indicator}")
        for indicator, weight in _IOS_INDICATORS:
            if indicator in filename:
                ios_score += weight
                matched.append(f"filename:{indicator}")

    # ── Content signals ─────────────────────────────────
    for indicator, weight in _ANDROID_INDICATORS:
        if indicator in scan_content:
            android_score += weight
            if f"filename:{indicator}" not in matched:
                matched.append(indicator)

    for indicator, weight in _IOS_INDICATORS:
        if indicator in scan_content:
            ios_score += weight
            if f"filename:{indicator}" not in matched:
                matched.append(indicator)

    # ── Timestamp format signals ────────────────────────
    android_ts_count = len(_ANDROID_TS_RE.findall(ts_content))
    ios_ts_count = len(_IOS_TS_RE.findall(ts_content))

    if android_ts_count > ios_ts_count * 2:
        android_score += 15
        matched.append("ts_format:YYYY-MM-DD")
    elif ios_ts_count > android_ts_count * 2:
        ios_score += 15
        matched.append("ts_format:YYYY/MM/DD")

    # ── Determine result ────────────────────────────────
    total = android_score + ios_score
    if total == 0:
        return PlatformDetectionResult(
            platform=Platform.UNKNOWN,
            confidence=0,
            matched_indicators=matched,
            reason="Hiçbir platform göstergesi bulunamadı.",
        )

    # Mixed platform detection
    if total > 0 and android_score > 0 and ios_score > 0:
        ratio = min(android_score, ios_score) / max(android_score, ios_score)
        if ratio > 0.6:  # Both scores are close
            return PlatformDetectionResult(
                platform=Platform.MIXED,
                confidence=int(50 + (1 - ratio) * 30),
                matched_indicators=matched,
                reason=f"Karışık sinyaller: Android={android_score}, iOS={ios_score}",
            )

    if android_score > ios_score:
        confidence = min(100, int((android_score / total) * 100))
        return PlatformDetectionResult(
            platform=Platform.ANDROID,
            confidence=confidence,
            matched_indicators=matched,
            reason=f"Android sinyalleri baskın (skor: {android_score} vs {ios_score})",
        )
    elif ios_score > android_score:
        confidence = min(100, int((ios_score / total) * 100))
        return PlatformDetectionResult(
            platform=Platform.IOS,
            confidence=confidence,
            matched_indicators=matched,
            reason=f"iOS sinyalleri baskın (skor: {ios_score} vs {android_score})",
        )
    else:
        return PlatformDetectionResult(
            platform=Platform.UNKNOWN,
            confidence=50,
            matched_indicators=matched,
            reason=f"Eşit sinyaller: Android={android_score}, iOS={ios_score}",
        )

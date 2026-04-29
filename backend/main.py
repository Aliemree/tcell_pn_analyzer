"""
NP_AI – VoIP Log Analysis System
FastAPI application entry point.
"""

from __future__ import annotations

import os
import sys
import tempfile
from typing import Optional

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# Add backend directory to path
sys.path.insert(0, os.path.dirname(__file__))

from models.schemas import (
    AnalysisResult, AnalyzeCaseResponse, AnalyzeRequest, AnalyzeTxnRequest,
    Classification, EventType, HistoryEntry, TxnAnalysisResponse, UploadResponse,
)
from parser.log_parser import detect_platform, extract_from_zip, parse_log_content
from event_engine.engine import extract_events
from event_engine.time_filter import filter_events_by_time
from sessionizer.sessionizer import sessionize
from timeline.builder import build_timeline, get_call_duration
from rule_engine.rules import classify
from ai_explainer.explainer import generate_explanation
from ai_explainer.report_generator import generate_structured_report
from txn_analyzer.analyzer import analyze_by_txn
from storage.db import save_result, get_history, get_result_by_id

# Event types that indicate an actual call (vs background XMPP keepalive)
_CALL_INDICATOR_EVENTS = {
    EventType.VOIP_PN, EventType.MISSED_CALL_PN,
    EventType.CALL_INITIATE, EventType.CALL_INCOMING, EventType.CALL_ACCEPT,
    EventType.RINGING, EventType.CONFERENCE_JOINED, EventType.CONFERENCE_WILL_JOIN,
    EventType.ICE_CONNECTED, EventType.ICE_FAILED, EventType.ICE_CHECKING,
    EventType.MEDIA_ESTABLISHED, EventType.P2P_ESTABLISHED, EventType.MEDIA_FLOWING,
    EventType.CALL_TERMINATED, EventType.CALL_MISSED, EventType.CALL_ERROR,
    EventType.CALL_UNREACHABLE, EventType.OFFER_SENT, EventType.OFFER_RECEIVED,
    EventType.ANSWER_RECEIVED, EventType.SETUP_TIME,
}


app = FastAPI(
    title="NP_AI – VoIP Log Analyzer",
    description="Production-grade VoIP log analysis for Push Notification, XMPP, and WebRTC call flows",
    version="1.0.0",
)

# CORS for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _analyze_log(
    content: str,
    filename: str = "",
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
) -> list[AnalysisResult]:
    """Core analysis pipeline for a single log file."""
    # 1. Parse
    platform, parsed_lines = parse_log_content(content)

    if not parsed_lines:
        return []

    # 2. Extract events
    events = extract_events(parsed_lines)

    if not events:
        return []

    # 3. Time filtering (if range provided)
    if start_time or end_time:
        events = filter_events_by_time(events, start_time, end_time)
        if not events:
            return []

    # 4. Sessionize
    sessions = sessionize(events, platform=platform)

    # 4.5. Filter out non-call sessions (background XMPP keepalive, etc.)
    sessions = [
        s for s in sessions
        if any(ev.event_type in _CALL_INDICATOR_EVENTS for ev in s.events)
    ]

    # 5. Analyze each session
    results: list[AnalysisResult] = []
    for session in sessions:
        # Build timeline
        timeline = build_timeline(session)

        # Classify
        classification, root_cause = classify(session)

        # Get duration
        duration = get_call_duration(session)

        # Build result
        result = AnalysisResult(
            call_id=session.call_id,
            room_name=session.room_name,
            classification=classification,
            root_cause=root_cause,
            timeline=timeline,
            explanation="",
            platform=platform,
            call_duration_sec=duration,
            event_count=len(session.events),
        )

        # Generate explanation + structured report
        result.explanation = generate_explanation(result)
        result.structured_report = generate_structured_report(result)

        results.append(result)

    return results


@app.get("/health")
async def health():
    return {"status": "ok", "service": "NP_AI VoIP Log Analyzer"}


@app.post("/api/analyze", response_model=UploadResponse)
async def analyze_log(
    file: UploadFile = File(...),
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
):
    """
    Upload a log file (.txt, .log) or ZIP archive for analysis.
    Optional query params: start_time, end_time for time range filtering.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    filename = file.filename.lower()

    # Validate file type
    allowed_extensions = (".txt", ".log", ".zip")
    if not any(filename.endswith(ext) for ext in allowed_extensions):
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Allowed: {', '.join(allowed_extensions)}"
        )

    # Read file content
    raw_data = await file.read()

    # Size limit: 50MB
    if len(raw_data) > 50 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large. Maximum 50MB.")

    try:
        all_results: list[AnalysisResult] = []

        if filename.endswith(".zip"):
            # Extract and analyze each log file from ZIP
            extracted = extract_from_zip(raw_data)
            if not extracted:
                return UploadResponse(
                    success=False,
                    results=[],
                    total_sessions=0,
                    error="No log files found in ZIP archive."
                )

            for name, content in extracted:
                results = _analyze_log(content, filename=name, start_time=start_time, end_time=end_time)
                all_results.extend(results)
        else:
            # Single text file
            try:
                content = raw_data.decode("utf-8")
            except UnicodeDecodeError:
                content = raw_data.decode("latin-1")

            all_results = _analyze_log(content, filename=file.filename or "", start_time=start_time, end_time=end_time)

        if not all_results:
            return UploadResponse(
                success=True,
                results=[],
                total_sessions=0,
                error="No VoIP call events detected in the uploaded log."
            )

        return UploadResponse(
            success=True,
            results=all_results,
            total_sessions=len(all_results),
        )

    except Exception as e:
        return UploadResponse(
            success=False,
            results=[],
            total_sessions=0,
            error=f"Analysis failed: {str(e)}"
        )


@app.post("/api/analyze-text", response_model=UploadResponse)
async def analyze_text(body: AnalyzeRequest):
    """
    Submit raw log text directly for analysis.
    Supports optional time filtering via start_time / end_time.

    Body: { "content": "...log text...", "start_time": "...", "end_time": "..." }
    """
    content = body.content
    if not content:
        raise HTTPException(status_code=400, detail="Missing 'content' field")

    if len(content) > 50 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Content too large. Maximum 50MB.")

    try:
        results = _analyze_log(
            content,
            start_time=body.start_time,
            end_time=body.end_time,
        )
        return UploadResponse(
            success=True,
            results=results,
            total_sessions=len(results),
        )
    except Exception as e:
        return UploadResponse(
            success=False,
            results=[],
            total_sessions=0,
            error=f"Analysis failed: {str(e)}"
        )


# ── TXN-ID Driven Analysis ─────────────────────────────────
@app.post("/api/analyze-txn", response_model=TxnAnalysisResponse)
async def analyze_txn(
    file: UploadFile = File(...),
    txn_id: str = "",
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
):
    """
    Analyze a log file focused on a specific txnId.
    Returns the full PN lifecycle for that transaction.

    - file: log file (.txt, .log) or .zip
    - txn_id: the transaction ID to focus on (REQUIRED)
    - start_time, end_time: optional time range
    """
    if not txn_id or not txn_id.strip():
        raise HTTPException(status_code=400, detail="txn_id is required")

    txn_id = txn_id.strip()

    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    filename = file.filename.lower()
    allowed_extensions = (".txt", ".log", ".zip")
    if not any(filename.endswith(ext) for ext in allowed_extensions):
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Allowed: {', '.join(allowed_extensions)}"
        )

    raw_data = await file.read()
    if len(raw_data) > 50 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large. Maximum 50MB.")

    try:
        if filename.endswith(".zip"):
            extracted = extract_from_zip(raw_data)
            if not extracted:
                return TxnAnalysisResponse(found=False, txn_id=txn_id, error="No log files in ZIP.")

            for name, zip_content in extracted:
                if txn_id in zip_content:
                    result = analyze_by_txn(zip_content, txn_id, start_time, end_time)
                    return TxnAnalysisResponse(**result)
            return TxnAnalysisResponse(
                found=False, txn_id=txn_id,
                error=f"txnId '{txn_id}' not found in any file within the ZIP."
            )
        else:
            try:
                text_content = raw_data.decode("utf-8")
            except UnicodeDecodeError:
                text_content = raw_data.decode("latin-1")

            result = analyze_by_txn(text_content, txn_id, start_time, end_time)
            return TxnAnalysisResponse(**result)

    except Exception as e:
        return TxnAnalysisResponse(
            found=False, txn_id=txn_id,
            error=f"Analysis failed: {str(e)}"
        )


# ── Unified Case Analysis ──────────────────────────────────
@app.post("/api/analyze-case", response_model=AnalyzeCaseResponse)
async def analyze_case(
    file: UploadFile = File(...),
    txn_id: Optional[str] = None,
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
):
    """
    Unified analysis endpoint. Determines mode automatically:
    - txn_id provided → TXN mode (scoped to txnId ±30s)
    - start_time/end_time provided → TIME mode (scoped to range)
    - both provided → COMBINED mode (txnId first, then time filter)
    - none provided → returns error (no blind full-log analysis)
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    txn_id = txn_id.strip() if txn_id else None
    start_time = start_time.strip() if start_time else None
    end_time = end_time.strip() if end_time else None

    # Must have at least one filter
    if not txn_id and not start_time and not end_time:
        return AnalyzeCaseResponse(
            success=False,
            mode="none",
            error="At least one filter is required: txnId or time range. "
                  "Upload the file first, then specify filters and click Analyze.",
        )

    filename = file.filename.lower()
    allowed_extensions = (".txt", ".log", ".zip")
    if not any(filename.endswith(ext) for ext in allowed_extensions):
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Allowed: {', '.join(allowed_extensions)}"
        )

    raw_data = await file.read()
    if len(raw_data) > 50 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large. Maximum 50MB.")

    try:
        content = raw_data.decode("utf-8")
    except UnicodeDecodeError:
        content = raw_data.decode("latin-1")

    filters_applied = {
        "txn_id": txn_id,
        "start_time": start_time,
        "end_time": end_time,
    }

    try:
        # ── MODE: TXN (with optional time) ──
        if txn_id:
            mode = "combined" if (start_time or end_time) else "txn"
            result = analyze_by_txn(content, txn_id, start_time, end_time)

            if not result.get("found"):
                return AnalyzeCaseResponse(
                    success=False, mode=mode, txn_id=txn_id,
                    error=result.get("error", f"txnId '{txn_id}' not found."),
                    filters_applied=filters_applied,
                )

            # Persist to SQLite
            ar = result.get("analysis_result")
            history_id = save_result(
                txn_id=txn_id,
                filename=file.filename,
                mode=mode,
                start_time=start_time,
                end_time=end_time,
                classification=result.get("classification"),
                root_cause=result.get("root_cause"),
                summary=result.get("summary"),
                pn_status=result.get("pn_status"),
                call_id=result.get("call_ids", [None])[0] if result.get("call_ids") else None,
                room_name=result.get("room_names", [None])[0] if result.get("room_names") else None,
                event_count=result.get("total_events", 0),
                result_json=ar.model_dump_json() if ar else None,
            )

            return AnalyzeCaseResponse(
                success=True,
                mode=mode,
                txn_id=txn_id,
                pn_status=result.get("pn_status"),
                pn_timestamp=result.get("pn_timestamp"),
                call_ids=result.get("call_ids", []),
                room_names=result.get("room_names", []),
                flow=result.get("flow"),
                classification=result.get("classification"),
                root_cause=result.get("root_cause"),
                summary=result.get("summary"),
                context_lines_count=result.get("context_lines_count", 0),
                total_events=result.get("total_events", 0),
                secondary_issues=result.get("secondary_issues", []),
                analysis_result=ar,
                filters_applied=filters_applied,
                history_id=history_id,
            )

        # ── MODE: TIME RANGE ONLY ──
        else:
            mode = "time"
            results = _analyze_log(
                content,
                filename=file.filename or "",
                start_time=start_time,
                end_time=end_time,
            )

            # Persist each result
            history_id = None
            for r in results:
                history_id = save_result(
                    filename=file.filename,
                    mode=mode,
                    start_time=start_time,
                    end_time=end_time,
                    classification=r.classification.value if r.classification else None,
                    root_cause=r.root_cause,
                    pn_status=r.pn_status,
                    call_id=r.call_id,
                    room_name=r.room_name,
                    event_count=r.event_count,
                    result_json=r.model_dump_json(),
                )

            if not results:
                return AnalyzeCaseResponse(
                    success=True, mode=mode,
                    error="No VoIP call events found in the specified time range.",
                    filters_applied=filters_applied,
                )

            return AnalyzeCaseResponse(
                success=True,
                mode=mode,
                results=results,
                total_sessions=len(results),
                filters_applied=filters_applied,
                history_id=history_id,
            )

    except Exception as e:
        return AnalyzeCaseResponse(
            success=False, mode="error",
            error=f"Analysis failed: {str(e)}",
            filters_applied=filters_applied,
        )


# ── History ─────────────────────────────────────────────────
@app.get("/api/history")
async def history(limit: int = 50):
    """Get recent analysis history."""
    rows = get_history(limit=limit)
    return {"history": rows}


@app.get("/api/history/{row_id}")
async def history_detail(row_id: int):
    """Get a single historical result by id."""
    row = get_result_by_id(row_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    return row

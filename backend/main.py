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
from fastapi.responses import JSONResponse, StreamingResponse

# Add backend directory to path
sys.path.insert(0, os.path.dirname(__file__))

from models.schemas import (
    AnalysisResult, AnalyzeCaseResponse, AnalyzeRequest, AnalyzeTxnRequest,
    Classification, EventType, HistoryEntry, TxnAnalysisResponse, UploadResponse,
    UploadPreviewResponse, FilePreviewInfo,
)
from parser.log_parser import detect_platform, extract_from_zip, parse_log_content
from utils.zip_handler import extract_zip_safe, get_supported_files
from utils.file_utils import detect_file_type, is_null_or_corrupt, decode_content, estimate_line_count
from utils.platform_detector import detect_platform_detailed
from utils.preview_scanner import scan_content
from event_engine.engine import extract_events
from event_engine.time_filter import filter_events_by_time
from sessionizer.sessionizer import sessionize
from timeline.builder import build_timeline, get_call_duration
from rule_engine.rules import classify
from ai_explainer.explainer import generate_explanation
from ai_explainer.report_generator import generate_structured_report
from txn_analyzer.analyzer import analyze_by_txn
from storage.db import save_result, get_history, get_result_by_id
from utils.enriched_event_builder import enrich_events
from canonical.state_builder import build_canonical_state
from canonical.state_classifier import classify_from_state
from canonical.summary_generator import generate_technical_summary, generate_user_summary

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

        # Classify (rule-engine)
        classification, root_cause = classify(session)

        # Get duration
        duration = get_call_duration(session)

        # ── Canonical state analysis ──
        enriched = enrich_events(session.events)
        canonical_state = build_canonical_state(enriched, platform=platform)
        canonical_result = classify_from_state(canonical_state)

        # Use canonical classifier's result if more specific than rule-engine
        # (canonical uses evidence-based state machine with CALL_ANALYTICS ground truth)
        canonical_classification = _map_canonical_to_classification(canonical_result.classification)
        if canonical_classification and classification == Classification.UNKNOWN_FAILURE:
            classification = canonical_classification
            root_cause = canonical_result.explanation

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
            pn_status=canonical_state.pn_state.value,
            token_status=canonical_state.token_state.value,
            xmpp_status=canonical_state.xmpp_state.value,
            ice_status=canonical_state.ice_state.value,
            final_state=canonical_state.termination_state.value,
            secondary_issues=canonical_result.secondary_issues,
        )

        # Generate explanation + structured report
        result.explanation = generate_explanation(result)
        result.structured_report = generate_structured_report(result)

        results.append(result)

    return results


def _map_canonical_to_classification(canonical_cls: str) -> Classification | None:
    """Map canonical classifier output to existing Classification enum."""
    mapping: dict[str, Classification] = {
        "CLIENT_CRASH": Classification.UNKNOWN_FAILURE,  # No dedicated enum yet
        "PN_FAILURE": Classification.PN_FAILURE,
        "RACE_CONDITION": Classification.RACE_CONDITION,
        "TOKEN_DELAY": Classification.RACE_CONDITION,
        "XMPP_FAILURE": Classification.XMPP_FAILURE,
        "GSM_CONFLICT": Classification.GSM_CONFLICT,
        "ICE_FAILURE": Classification.ICE_FAILURE,
        "MEDIA_FAILURE": Classification.NETWORK_FAILURE,
        "NETWORK_FAILURE": Classification.NETWORK_FAILURE,
        "CALL_MISSED": Classification.CALL_MISSED_CLASSIFICATION,
        "CALL_UNREACHABLE": Classification.CALL_UNREACHABLE_CLASSIFICATION,
        "TIMEOUT_FAILURE": Classification.TIMEOUT_FAILURE,
        "CALL_SUCCESS": Classification.CALL_SUCCESS,
        "NORMAL_USER_TERMINATION": Classification.CALL_SUCCESS,
    }
    return mapping.get(canonical_cls)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "NP_AI VoIP Log Analyzer"}


# ── Preview Upload ──────────────────────────────────────────
@app.post("/api/preview-upload", response_model=UploadPreviewResponse)
async def preview_upload(file: UploadFile = File(...)):
    """
    Upload a file for preview scanning.
    Returns file metadata, detected platform, content statistics,
    and warnings — WITHOUT running full analysis.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    filename = file.filename
    filename_lower = filename.lower()
    allowed_extensions = (".txt", ".log", ".zip")
    if not any(filename_lower.endswith(ext) for ext in allowed_extensions):
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Allowed: {', '.join(allowed_extensions)}"
        )

    raw_data = await file.read()
    if len(raw_data) > 50 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large. Maximum 50MB.")

    file_type = detect_file_type(filename, raw_data)
    is_zip = file_type == "zip"

    response = UploadPreviewResponse(
        uploaded_filename=filename,
        file_type=file_type,
        is_zip=is_zip,
        total_size_bytes=len(raw_data),
    )

    try:
        if is_zip:
            extraction = extract_zip_safe(raw_data)
            response.total_files_detected = extraction.total_files_in_zip
            response.supported_files_count = extraction.supported_count
            response.ignored_files_count = extraction.ignored_count
            response.corrupted_files_count = extraction.corrupted_count
            response.parse_warnings.extend(extraction.warnings)

            # Scan each supported file
            combined_lines = 0
            all_platforms = []
            for ef in extraction.files:
                fi = FilePreviewInfo(
                    filename=ef.filename,
                    file_type="txt" if ef.is_supported else "unsupported",
                    size_bytes=ef.size,
                    is_supported=ef.is_supported,
                    skip_reason=ef.skip_reason,
                )
                if ef.is_supported and ef.content:
                    # Platform detection per file
                    pdet = detect_platform_detailed(ef.content, filename=ef.filename)
                    fi.detected_platform = pdet.platform.value
                    fi.estimated_line_count = estimate_line_count(ef.content)
                    combined_lines += fi.estimated_line_count
                    all_platforms.append(pdet)

                    # Scan content
                    scan = scan_content(ef.content)
                    response.detected_txn_ids_count += scan.txn_id_count
                    response.detected_call_ids_count += scan.call_id_count
                    response.detected_room_names_count += scan.room_name_count
                    response.detected_jids_count += scan.jid_count
                    response.pn_related_lines_count += scan.pn_lines
                    response.xmpp_related_lines_count += scan.xmpp_lines
                    response.ice_related_lines_count += scan.ice_lines
                    response.crash_related_lines_count += scan.crash_lines
                    response.network_related_lines_count += scan.network_lines
                    response.call_related_lines_count += scan.call_lines
                    response.possible_call_sessions_count += scan.estimated_sessions
                    if scan.pii_detected:
                        response.pii_detected = True
                    # Timestamp range
                    if scan.min_timestamp and (not response.min_timestamp or scan.min_timestamp < response.min_timestamp):
                        response.min_timestamp = scan.min_timestamp
                    if scan.max_timestamp and (not response.max_timestamp or scan.max_timestamp > response.max_timestamp):
                        response.max_timestamp = scan.max_timestamp

                    # Persist actual identifier values into FilePreviewInfo
                    fi.detected_txn_ids = scan.txn_ids
                    fi.detected_call_ids = scan.call_ids_list
                    fi.detected_room_names = scan.room_names_list

                    # Accumulate unique txnIds for top-level response (capped at 50)
                    for tid in scan.txn_ids:
                        if tid not in response.detected_txn_ids:
                            response.detected_txn_ids.append(tid)
                    for cid in scan.call_ids_list:
                        if cid not in response.detected_call_ids:
                            response.detected_call_ids.append(cid)

                response.files.append(fi)

            response.estimated_line_count = combined_lines

            # Aggregate platform
            if all_platforms:
                from collections import Counter
                platform_counts = Counter(p.platform.value for p in all_platforms)
                dominant = platform_counts.most_common(1)[0]
                response.detected_platform = dominant[0]

        else:
            # Single file
            if is_null_or_corrupt(raw_data):
                response.success = False
                response.corrupted_files_count = 1
                response.supported_files_count = 0
                response.error = (
                    "Yüklediğiniz dosya okunamadı. Dosya bozuk veya boş veri içeriyor. "
                    "Lütfen BiP uygulama loglarını dışa aktararak tekrar deneyin."
                )
                return response

            content = decode_content(raw_data)
            response.estimated_line_count = estimate_line_count(content)

            # Platform
            pdet = detect_platform_detailed(content, filename=filename)
            response.detected_platform = pdet.platform.value
            response.platform_details = pdet.reason

            # Scan
            scan = scan_content(content)
            response.detected_txn_ids_count = scan.txn_id_count
            response.detected_call_ids_count = scan.call_id_count
            response.detected_room_names_count = scan.room_name_count
            response.detected_jids_count = scan.jid_count
            response.pn_related_lines_count = scan.pn_lines
            response.xmpp_related_lines_count = scan.xmpp_lines
            response.ice_related_lines_count = scan.ice_lines
            response.crash_related_lines_count = scan.crash_lines
            response.network_related_lines_count = scan.network_lines
            response.call_related_lines_count = scan.call_lines
            response.possible_call_sessions_count = scan.estimated_sessions
            response.pii_detected = scan.pii_detected
            response.min_timestamp = scan.min_timestamp
            response.max_timestamp = scan.max_timestamp
            response.detected_txn_ids = scan.txn_ids
            response.detected_call_ids = scan.call_ids_list

    except Exception as e:
        response.success = False
        response.error = f"Preview başarısız: {str(e)}"

    return response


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

    # Handle zip files
    if filename.endswith(".zip"):
        extraction = extract_zip_safe(raw_data)
        supported = get_supported_files(extraction)
        if not supported:
            return AnalyzeCaseResponse(
                success=False, mode="none",
                error="ZIP dosyasında desteklenen log dosyası bulunamadı.",
            )
        # Combine all supported file contents
        content = "\n".join(text for _, text in supported)
    else:
        if is_null_or_corrupt(raw_data):
            return AnalyzeCaseResponse(
                success=False, mode="none",
                error="Dosya okunamadı. Dosya bozuk veya boş veri içeriyor.",
            )
        content = decode_content(raw_data)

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


# ── Export ──────────────────────────────────────────────────
import csv
import io
import json as _json
from pydantic import BaseModel as _BaseModel

class ExportRequest(_BaseModel):
    results: list[dict]
    format: str = "csv"  # csv | json


@app.post("/api/export")
async def export_results(req: ExportRequest):
    """Export analysis results as CSV or JSON file."""
    if not req.results:
        raise HTTPException(status_code=400, detail="No results to export")

    if req.format == "json":
        content = _json.dumps(req.results, ensure_ascii=False, indent=2)
        return StreamingResponse(
            io.BytesIO(content.encode("utf-8")),
            media_type="application/json",
            headers={"Content-Disposition": "attachment; filename=analysis_results.json"},
        )

    # CSV export
    csv_fields = [
        "session", "platform", "classification", "root_cause",
        "pn_status", "token_status", "xmpp_status", "ice_status",
        "final_state", "call_duration_sec", "event_count", "secondary_issues",
    ]
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=csv_fields, extrasaction="ignore")
    writer.writeheader()
    for i, r in enumerate(req.results):
        row = {
            "session": i + 1,
            "platform": r.get("platform", ""),
            "classification": r.get("classification", ""),
            "root_cause": r.get("root_cause", ""),
            "pn_status": r.get("pn_status", ""),
            "token_status": r.get("token_status", ""),
            "xmpp_status": r.get("xmpp_status", ""),
            "ice_status": r.get("ice_status", ""),
            "final_state": r.get("final_state", ""),
            "call_duration_sec": r.get("call_duration_sec", ""),
            "event_count": r.get("event_count", ""),
            "secondary_issues": "; ".join(r.get("secondary_issues", [])),
        }
        writer.writerow(row)

    csv_bytes = buf.getvalue().encode("utf-8-sig")  # BOM for Excel compat
    return StreamingResponse(
        io.BytesIO(csv_bytes),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=analysis_results.csv"},
    )



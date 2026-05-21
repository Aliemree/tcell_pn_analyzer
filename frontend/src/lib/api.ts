export interface CanonicalState {
  pn_state?: string | null;
  ui_state?: string | null;
  token_state?: string | null;
  xmpp_state?: string | null;
  signaling_state?: string | null;
  ice_state?: string | null;
  media_state?: string | null;
  crash_state?: string | null;
  network_state?: string | null;
  termination_state?: string | null;
}

export interface TimelineEntry {
  timestamp: string;
  event_type: string;
  description: string;
  delta_ms: number | null;
}

export interface ConsistencyResult {
  is_consistent: boolean;
  detected_conflicts: unknown[];
  auto_corrected_fields: { field: string; old_value: string; new_value: string; reason: string }[];
  warnings: string[];
  final_safe_classification: string | null;
}

export interface ConfidenceBreakdown {
  total_score: number;
  evidence_score: number;
  state_completeness_score: number;
  consistency_score: number;
  pattern_match_score: number;
  context_coverage_score: number;
  explanation: string;
  limiting_factors: string[];
}

export interface ActionItem {
  action_title: string;
  who_should_check: string;
  priority: string;
  explanation: string;
  concrete_next_step: string;
}

export interface AnalysisResult {
  call_id: string | null;
  room_name: string | null;
  classification: string;
  root_cause: string;
  timeline: TimelineEntry[];
  explanation: string;
  platform: string;
  event_count: number;
  time_range: string | null;
  pn_status: string | null;
  pn_timestamp: string | null;
  token_status: string | null;
  xmpp_status: string | null;
  ice_status: string | null;
  final_state: string | null;
  structured_report: string | null;
  secondary_issues: string[];
  // B/A Client info
  caller_msisdn: string | null;    // B client (log owner)
  callee_msisdn: string | null;    // A client (remote party)
  call_direction: string | null;   // "outgoing" | "incoming"
  call_resume_count: number;       // Number of times the app re-activated during the call
  // BIP VoIP Protocol fields
  call_number: number | null;
  call_start_time: string | null;
  answer_time: string | null;
  call_end_reason: string | null;
  call_end_subreason: string | null;
  os_type: string | null;
  os_version: string | null;
  consistency?: ConsistencyResult | null;
  confidence?: ConfidenceBreakdown | null;
  action_items?: ActionItem[];
  canonical_state?: CanonicalState | null;
}

export interface UploadResponse {
  success: boolean;
  results: AnalysisResult[];
  total_sessions: number;
  error?: string | null;
}

export interface TxnFlow {
  pn_received?: boolean;
  app_wake: boolean;
  token_ready?: boolean;
  token_missing?: boolean;
  token_delayed?: boolean;
  token: string;
  xmpp_connected?: boolean;
  xmpp_error?: boolean;
  xmpp: string;
  ice_connected?: boolean;
  ice_failed?: boolean;
  ice_checking?: boolean;
  ice_timeout?: boolean;
  ice: string;
  media_active?: boolean;
  media: string;
  ringing: boolean;
  call_answered?: boolean;
  call_terminated: boolean;
  call_missed: boolean;
  conference_joined?: boolean;
  call_initiate?: boolean;
  jingle_timeout?: boolean;
  js_crash?: boolean;
  sdp_answer?: boolean;
  sdp_offer?: boolean;
}

export interface TxnAnalysisResponse {
  found: boolean;
  txn_id: string;
  error?: string | null;
  pn_status?: string | null;
  pn_timestamp?: string | null;
  call_ids: string[];
  room_names: string[];
  jids: string[];
  flow?: TxnFlow | null;
  classification?: string | null;
  root_cause?: string | null;
  summary?: string | null;
  context_lines_count: number;
  total_events: number;
  secondary_issues: string[];
  analysis_result?: AnalysisResult | null;
  pn_phase_timings?: PnPhaseTimings | null;
}

export interface PnPhaseTimings {
  pn_received_at: string;
  initiate_received_ms: number | null;
  token_check_ms: number | null;
  token_ready_ms: number | null;
  token_was_delayed: boolean;
  token_not_received: boolean;
}

const API_BASE = "/api";

export async function analyzeLog(
  file: File,
  startTime?: string,
  endTime?: string
): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append("file", file);

  const params = new URLSearchParams();
  if (startTime) params.set("start_time", startTime);
  if (endTime) params.set("end_time", endTime);
  const qs = params.toString();

  const res = await fetch(`${API_BASE}/analyze${qs ? `?${qs}` : ""}`, {
    method: "POST",
    body: formData,
  });

  if (!res.ok) {
    throw new Error(`HTTP ${res.status}: ${res.statusText}`);
  }

  return res.json();
}

export async function analyzeTxn(
  file: File,
  txnId: string,
  startTime?: string,
  endTime?: string
): Promise<TxnAnalysisResponse> {
  const formData = new FormData();
  formData.append("file", file);

  const params = new URLSearchParams();
  params.set("txn_id", txnId);
  if (startTime) params.set("start_time", startTime);
  if (endTime) params.set("end_time", endTime);
  const qs = params.toString();

  const res = await fetch(`${API_BASE}/analyze-txn?${qs}`, {
    method: "POST",
    body: formData,
  });

  if (!res.ok) {
    throw new Error(`HTTP ${res.status}: ${res.statusText}`);
  }

  return res.json();
}

// ── Unified Case Analysis ──────────────────────────────────
export interface AnalyzeCaseResponse {
  success: boolean;
  mode: string;
  error?: string | null;
  txn_id?: string | null;
  pn_status?: string | null;
  pn_timestamp?: string | null;
  call_ids: string[];
  room_names: string[];
  flow?: TxnFlow | null;
  classification?: string | null;
  root_cause?: string | null;
  summary?: string | null;
  context_lines_count: number;
  total_events: number;
  secondary_issues: string[];
  analysis_result?: AnalysisResult | null;
  results: AnalysisResult[];
  total_sessions: number;
  filters_applied?: Record<string, string | null> | null;
  history_id?: number | null;
  /** Populated in both TXN and TIME modes (top-level, not inside analysis_result) */
  canonical_state?: CanonicalState | null;
  enriched_events?: unknown[] | null;
  evidence_lines?: unknown[] | null;
  pn_phase_timings?: PnPhaseTimings | null;
}

export async function analyzeCase(
  file: File,
  txnId?: string,
  startTime?: string,
  endTime?: string
): Promise<AnalyzeCaseResponse> {
  const formData = new FormData();
  formData.append("file", file);

  const params = new URLSearchParams();
  if (txnId) params.set("txn_id", txnId);
  if (startTime) params.set("start_time", startTime);
  if (endTime) params.set("end_time", endTime);
  const qs = params.toString();

  const res = await fetch(`${API_BASE}/analyze-case${qs ? `?${qs}` : ""}`, {
    method: "POST",
    body: formData,
  });

  if (!res.ok) {
    throw new Error(`HTTP ${res.status}: ${res.statusText}`);
  }

  return res.json();
}

// ── History ────────────────────────────────────────────────
export interface HistoryEntry {
  id: number;
  created_at: string;
  txn_id: string | null;
  filename: string | null;
  mode: string;
  classification: string | null;
  pn_status: string | null;
  call_id: string | null;
  event_count: number;
  summary: string | null;
}

export async function getHistory(
  limit: number = 50
): Promise<{ history: HistoryEntry[] }> {
  const res = await fetch(`${API_BASE}/history?limit=${limit}`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

// ── Upload Preview ─────────────────────────────────────────
export interface FilePreviewInfo {
  filename: string;
  file_type: string;
  size_bytes: number;
  is_supported: boolean;
  is_call_relevant: boolean;
  skip_reason?: string | null;
  detected_platform?: string | null;
  estimated_line_count: number;
  detected_txn_ids: string[];
  detected_call_ids: string[];
  detected_room_names: string[];
}

export interface UploadPreviewResponse {
  success: boolean;
  uploaded_filename: string;
  file_type: string;
  is_zip: boolean;
  total_files_detected: number;
  supported_files_count: number;
  ignored_files_count: number;
  corrupted_files_count: number;
  total_size_bytes: number;
  estimated_line_count: number;
  detected_platform?: string | null;
  platform_details?: string | null;
  min_timestamp?: string | null;
  max_timestamp?: string | null;
  detected_txn_ids_count: number;
  detected_call_ids_count: number;
  detected_room_names_count: number;
  detected_jids_count: number;
  detected_txn_ids: string[];
  detected_call_ids: string[];
  pn_related_lines_count: number;
  xmpp_related_lines_count: number;
  ice_related_lines_count: number;
  crash_related_lines_count: number;
  network_related_lines_count: number;
  call_related_lines_count: number;
  parse_warnings: string[];
  security_warnings: string[];
  pii_detected: boolean;
  files: FilePreviewInfo[];
  error?: string | null;
}

export async function previewUpload(
  file: File
): Promise<UploadPreviewResponse> {
  const formData = new FormData();
  formData.append("file", file);

  const res = await fetch(`${API_BASE}/preview-upload`, {
    method: "POST",
    body: formData,
  });

  if (!res.ok) {
    throw new Error(`HTTP ${res.status}: ${res.statusText}`);
  }

  return res.json();
}

// ── Export ──────────────────────────────────────────────────
export async function exportResults(
  results: AnalysisResult[],
  format: "csv" | "json" = "csv"
): Promise<void> {
  const res = await fetch(`${API_BASE}/export`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ results, format }),
  });

  if (!res.ok) throw new Error(`Export failed: HTTP ${res.status}`);

  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `analysis_results.${format}`;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

// ── Dashboard ──────────────────────────────────────────────
export interface DashboardResponse {
  total_analyses: number;
  last_7_days_analyses: number;
  critical_cases_count: number;
  pn_problem_count: number;
  xmpp_problem_count: number;
  ice_media_problem_count: number;
  crash_count: number;
  average_confidence: number;
  recent_analyses: HistoryEntry[];
  top_root_causes: { classification: string; count: number }[];
}

export async function getDashboard(): Promise<DashboardResponse> {
  const res = await fetch(`${API_BASE}/dashboard`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

// ── Critical Scan ──────────────────────────────────────────
export interface CriticalCase {
  case_id: string;
  classification: string;
  severity: string;
  confidence: number;
  timestamp?: string | null;
  source_file?: string | null;
  short_summary: string;
  evidence_count: number;
  issue_codes: string[];
}

export interface CriticalScanResponse {
  success: boolean;
  total_sessions: number;
  /** Count of critical sessions (not the list — see critical_cases for the list) */
  critical_sessions: number;
  grouped_by_classification: Record<string, number>;
  top_issues: string[];
  critical_cases: CriticalCase[];
  error?: string | null;
}

export async function scanCritical(file: File): Promise<CriticalScanResponse> {
  const formData = new FormData();
  formData.append("file", file);
  const res = await fetch(`${API_BASE}/scan-critical`, { method: "POST", body: formData });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

// ── Scan All ───────────────────────────────────────────────
export interface SessionSummary {
  session_id: string;
  start_time?: string | null;
  end_time?: string | null;
  event_count: number;
  classification: string;
  severity: string;
  confidence: number;
  is_critical: boolean;
  identifiers?: unknown | null;
}

export interface FullScanResponse {
  success: boolean;
  detected_call_sessions: number;
  sessions: SessionSummary[];
  success_count: number;
  failure_count: number;
  root_cause_distribution: Record<string, number>;
  error?: string | null;
}

export async function scanAll(file: File): Promise<FullScanResponse> {
  const formData = new FormData();
  formData.append("file", file);
  const res = await fetch(`${API_BASE}/scan-all`, { method: "POST", body: formData });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

// ── History Delete ─────────────────────────────────────────
export async function deleteHistory(id: number): Promise<void> {
  const res = await fetch(`${API_BASE}/history/${id}`, { method: "DELETE" });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
}

// ── Report Endpoints ───────────────────────────────────────
export async function getReport(analysisId: number, type: "executive" | "technical" | "full"): Promise<{ format?: string; content?: string }> {
  const res = await fetch(`${API_BASE}/report/${analysisId}/${type}`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

// ── History Filtered ───────────────────────────────────────
export interface HistoryFilterParams {
  classification?: string;
  txn_id?: string;
  call_id?: string;
  start_date?: string;
  end_date?: string;
  sort_by?: string;
  sort_order?: string;
  limit?: number;
  offset?: number;
}

export async function getHistoryFiltered(params: HistoryFilterParams): Promise<{ history: HistoryEntry[]; total_count: number }> {
  const qs = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => { if (v !== undefined) qs.set(k, String(v)); });
  const res = await fetch(`${API_BASE}/history-filtered?${qs.toString()}`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

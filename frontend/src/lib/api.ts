export interface TimelineEntry {
  timestamp: string;
  event_type: string;
  description: string;
  delta_ms: number | null;
}

export interface AnalysisResult {
  call_id: string | null;
  room_name: string | null;
  classification: string;
  root_cause: string;
  timeline: TimelineEntry[];
  explanation: string;
  platform: string;
  call_duration_sec: number | null;
  event_count: number;
  time_range: string | null;
  pn_status: string | null;
  token_status: string | null;
  xmpp_status: string | null;
  ice_status: string | null;
  final_state: string | null;
  structured_report: string | null;
  secondary_issues: string[];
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
  possible_call_sessions_count: number;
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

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
  app_wake: boolean;
  token: string;
  xmpp: string;
  ice: string;
  media: string;
  ringing: boolean;
  call_terminated: boolean;
  call_missed: boolean;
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

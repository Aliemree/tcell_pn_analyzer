"use client";

import { useState, useEffect } from "react";
import LogUploader from "@/components/LogUploader";
import AnalysisResultCard from "@/components/AnalysisResult";
import TxnResult from "@/components/TxnResult";
import UploadPreviewCard from "@/components/UploadPreviewCard";
import {
  AnalysisResult,
  AnalyzeCaseResponse,
  UploadPreviewResponse,
  analyzeCase,
  previewUpload,
} from "@/lib/api";
import { getPnIssueLabel, isPnNotReceived, isPnReceived } from "@/lib/pn";

type Step = "upload" | "configure" | "results";

// ── Semantic color system ──────────────────────────────────
// SUCCESS=green · MISSED/UNREACHABLE=slate · WARNING(GSM/TIMEOUT/DELAY)=amber · ERROR=red

type ClsColors = { dot: string; text: string; badge: string };

function clsColors(cls: string | null): ClsColors {
  const c = (cls || "").toUpperCase();
  if (c === "CALL_SUCCESS" || c === "SUCCESS")
    return { dot: "bg-emerald-400", text: "text-emerald-400", badge: "bg-emerald-500/10 border-emerald-500/20 text-emerald-300" };
  if (c.includes("MISSED") || c.includes("UNREACHABLE"))
    return { dot: "bg-slate-500", text: "text-slate-400", badge: "bg-slate-500/10 border-slate-600 text-slate-400" };
  if (c.includes("TOKEN_DELAY") || c.includes("TIMEOUT") || c.includes("GSM"))
    return { dot: "bg-amber-400", text: "text-amber-400", badge: "bg-amber-500/10 border-amber-500/20 text-amber-300" };
  return { dot: "bg-red-400", text: "text-red-400", badge: "bg-red-500/10 border-red-500/20 text-red-300" };
}

function clsLabel(cls: string | null): string {
  return (cls || "UNKNOWN").replace(/_CLASSIFICATION$/, "").replace(/_/g, " ");
}

// ── Session sidebar item ────────────────────────────────────

function SessionListItem({
  result,
  index,
  isSelected,
  onClick,
}: {
  result: AnalysisResult;
  index: number;
  isSelected: boolean;
  onClick: () => void;
}) {
  const { dot, text } = clsColors(result.classification);

  // call_id tam hali — kırpma yok, break-all ile satır atlar
  const fullId = result.call_id || result.room_name || `Session #${index + 1}`;

  // sadece saat kısmı
  const ts = (result.call_start_time || result.time_range || "")
    .split(" ")[1]?.slice(0, 8) || "";

  return (
    <button
      onClick={onClick}
      className={`w-full text-left px-4 py-3 border-b border-gray-800/60 transition-colors ${
        isSelected
          ? "bg-blue-500/[0.08] border-l-[3px] border-l-blue-500"
          : "hover:bg-white/[0.03] border-l-[3px] border-l-transparent"
      }`}
    >
      {/* Row 1: dot + classification + timestamp */}
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-start gap-2 min-w-0">
          <div className={`w-2 h-2 rounded-full shrink-0 mt-[3px] ${dot}`} />
          <span className={`text-[13px] font-semibold leading-tight ${text}`}>
            {clsLabel(result.classification)}
          </span>
        </div>
        {ts && (
          <span className="text-[10px] font-mono text-gray-600 shrink-0 mt-[3px]">{ts}</span>
        )}
      </div>
      {/* Row 2: call_id tam hali */}
      <div className="mt-1 pl-4 leading-snug" title={fullId}>
        <span className="text-[10px] text-gray-600 uppercase tracking-wider mr-1">call_id:</span>
        <span className="text-[11px] font-mono text-gray-400 break-all">{fullId}</span>
      </div>
    </button>
  );
}

// ── Step indicator ─────────────────────────────────────────

function StepIndicator({ current }: { current: Step }) {
  const steps: { key: Step; label: string }[] = [
    { key: "upload", label: "Upload File" },
    { key: "configure", label: "Configure" },
    { key: "results", label: "Results" },
  ];
  const idx = steps.findIndex((s) => s.key === current);

  return (
    <div className="border-b border-gray-800 bg-[var(--bg-secondary)]">
      <div className="max-w-4xl mx-auto px-4 py-3">
        <div className="flex items-center justify-center gap-0">
          {steps.map((step, i) => (
            <div key={step.key} className="flex items-center">
              <div
                className={`flex items-center gap-2 ${
                  i < idx ? "text-emerald-400" : i === idx ? "text-blue-400" : "text-gray-600"
                }`}
              >
                <div
                  className={`w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold border-2 transition-all ${
                    i < idx
                      ? "bg-emerald-500/20 border-emerald-400"
                      : i === idx
                      ? "bg-blue-500/20 border-blue-400"
                      : "bg-transparent border-gray-700"
                  }`}
                >
                  {i < idx ? "✓" : i + 1}
                </div>
                <span
                  className={`text-sm font-medium hidden sm:block ${
                    i === idx ? "text-blue-400" : i < idx ? "text-emerald-400" : "text-gray-600"
                  }`}
                >
                  {step.label}
                </span>
              </div>
              {i < steps.length - 1 && (
                <div
                  className={`h-px w-10 sm:w-20 mx-2 sm:mx-4 transition-colors ${
                    i < idx ? "bg-emerald-500/50" : "bg-gray-700"
                  }`}
                />
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

// ── Main page ──────────────────────────────────────────────

export default function Home() {
  const [step, setStep] = useState<Step>("upload");
  const [loading, setLoading] = useState(false);
  const [caseResult, setCaseResult] = useState<AnalyzeCaseResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [pendingFile, setPendingFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<UploadPreviewResponse | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [configureKey, setConfigureKey] = useState(0);
  const [selectedResultIndex, setSelectedResultIndex] = useState(0);

  const results = caseResult?.results || [];

  useEffect(() => {
    setSelectedResultIndex(0);
  }, [caseResult]);

  const handleFileSelect = async (file: File) => {
    setPendingFile(file);
    setError(null);
    setCaseResult(null);
    setPreview(null);
    setStep("configure");
    setPreviewLoading(true);
    try {
      const prev = await previewUpload(file);
      setPreview(prev);
    } catch {
      // silent
    } finally {
      setPreviewLoading(false);
    }
  };

  const handleAnalyze = async (params: {
    txnId?: string;
    startTime?: string;
    endTime?: string;
  }) => {
    if (!pendingFile) return;
    setLoading(true);
    setError(null);
    setCaseResult(null);
    try {
      const response = await analyzeCase(
        pendingFile,
        params.txnId || undefined,
        params.startTime || undefined,
        params.endTime || undefined
      );
      setCaseResult(response);
      if (response.success) {
        if (response.mode === "txn" && (response.total_events ?? 0) === 0) {
          setError(`TxnID '${params.txnId}' was not found in this log file.`);
        } else if (response.mode === "time" && (response.total_sessions ?? 0) === 0) {
          setError("No VoIP sessions were found in the selected time range.");
        } else {
          setStep("results");
        }
      } else {
        setError(response.error || "Analysis failed.");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "An unknown error occurred.");
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setStep("upload");
    setPendingFile(null);
    setPreview(null);
    setCaseResult(null);
    setError(null);
  };

  const handleBackToConfigure = () => {
    setStep("configure");
    setCaseResult(null);
    setError(null);
    setConfigureKey((k) => k + 1);
  };

  const pnClearCount = results.filter((r) => isPnReceived(r.pn_status) && !getPnIssueLabel(r)).length;
  const pnIssueCount = results.filter((r) => isPnReceived(r.pn_status) && !!getPnIssueLabel(r)).length;
  const pnNotReceivedCount = results.filter((r) => isPnNotReceived(r.pn_status)).length;

  const isTxnMode = caseResult?.mode === "txn" || caseResult?.mode === "combined";
  const isTimeMode = caseResult?.mode === "time" && results.length > 0;

  return (
    <div className="min-h-screen bg-[var(--bg-primary)]">
      <StepIndicator current={step} />

      {/* ── UPLOAD & CONFIGURE ─────────────────────────────── */}
      {step !== "results" && (
        <div className="max-w-4xl mx-auto px-4 py-8">

          {step === "upload" && (
            <div className="space-y-8">
              <div className="text-center pt-6 pb-2">
                <div className="inline-flex items-center gap-3 mb-3">
                  <span className="text-5xl">📡</span>
                  <h1 className="text-4xl font-bold bg-gradient-to-r from-blue-400 to-cyan-400 bg-clip-text text-transparent">
                    EchoLens
                  </h1>
                </div>
                <p className="text-gray-300 text-lg font-medium">VoIP Log Analysis Platform</p>
                <p className="text-gray-500 text-sm mt-1">
                  Push Notification · XMPP · WebRTC · ICE · Call Lifecycle
                </p>
              </div>

              <div className="bg-[var(--bg-card)] rounded-2xl border border-gray-700 p-8">
                <div className="text-center mb-6">
                  <h2 className="text-xl font-semibold text-gray-200">Upload your log file</h2>
                  <p className="text-gray-500 text-sm mt-2">
                    A single <span className="text-gray-400 font-mono">.txt</span> file or a{" "}
                    <span className="text-gray-400 font-mono">.zip</span> archive containing multiple logs
                  </p>
                </div>
                <LogUploader onUpload={handleFileSelect} isLoading={previewLoading} />
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mt-8">
                  {[
                    { icon: "🔑", title: "Analyze by TxnID", desc: "End-to-end call trace by entering the transaction ID from the PN payload" },
                    { icon: "⏱", title: "Time Range", desc: "Scan every VoIP session that falls within a chosen time window" },
                    { icon: "🤖", title: "Auto Detection", desc: "The system extracts TxnID, CallID, and session info automatically" },
                  ].map(({ icon, title, desc }) => (
                    <div key={title} className="bg-[var(--bg-primary)] rounded-xl border border-gray-700/60 p-4 text-center">
                      <div className="text-3xl mb-2">{icon}</div>
                      <div className="text-sm font-semibold text-gray-300">{title}</div>
                      <div className="text-xs text-gray-500 mt-1 leading-relaxed">{desc}</div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {step === "configure" && (
            <div className="space-y-4">
              <div className="flex items-center gap-3">
                <button
                  onClick={handleReset}
                  className="text-gray-500 hover:text-gray-300 transition-colors text-sm flex items-center gap-1.5"
                >
                  ← Back
                </button>
                <div className="flex-1 h-px bg-gray-800" />
                <span className="text-xs text-gray-600 font-mono truncate max-w-[220px]">
                  {pendingFile?.name}
                </span>
              </div>

              {previewLoading ? (
                <div className="bg-[var(--bg-card)] rounded-2xl border border-gray-700 p-16 flex flex-col items-center justify-center gap-4">
                  <svg className="animate-spin h-10 w-10 text-blue-400" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                  </svg>
                  <div className="text-center">
                    <p className="text-gray-300 font-medium">Scanning file…</p>
                    <p className="text-gray-500 text-sm mt-1">Detecting TxnIDs, CallIDs, and session information</p>
                  </div>
                </div>
              ) : preview ? (
                <UploadPreviewCard
                  key={configureKey}
                  preview={preview}
                  onAnalyze={handleAnalyze}
                  isLoading={loading}
                  error={error}
                />
              ) : (
                <div className="bg-[var(--bg-card)] rounded-2xl border border-gray-700 p-8 text-center space-y-4">
                  <p className="text-gray-400">Could not load file preview, but analysis can still proceed.</p>
                  {error && <p className="text-red-400 text-sm">{error}</p>}
                  <button
                    onClick={() => handleAnalyze({})}
                    disabled={loading}
                    className="px-6 py-3 bg-gradient-to-r from-blue-600 to-cyan-600 hover:from-blue-500 hover:to-cyan-500 disabled:from-gray-700 disabled:to-gray-700 text-white font-bold rounded-xl transition-all"
                  >
                    {loading ? "Analyzing…" : "🔍 Start Analysis"}
                  </button>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* ── RESULTS ──────────────────────────────────────────── */}
      {step === "results" && caseResult && (
        <div className="flex flex-col" style={{ height: "calc(100vh - 53px)" }}>

          {/* Top bar */}
          <div className="shrink-0 border-b border-gray-800 bg-[var(--bg-secondary)] px-5 py-2.5 flex items-center justify-between gap-4">
            <div className="flex items-center gap-3 min-w-0">
              <span className="text-sm font-semibold text-gray-200">Results</span>
              <span className="text-xs font-mono text-gray-500 truncate max-w-[260px]">
                {pendingFile?.name}
              </span>
            </div>
            <div className="flex items-center gap-2 shrink-0">
              {caseResult.history_id && (
                <span className="text-xs px-2 py-0.5 rounded-full bg-gray-700/60 text-gray-400 border border-gray-700">
                  #{caseResult.history_id}
                </span>
              )}
              <span className="text-xs px-2 py-0.5 rounded-full bg-blue-500/10 border border-blue-500/20 text-blue-400 font-mono uppercase">
                {caseResult.mode}
              </span>
              <button
                onClick={handleBackToConfigure}
                className="px-3 py-1 bg-[var(--bg-card)] rounded-lg border border-gray-700 text-gray-400 hover:border-blue-500/40 hover:text-blue-400 text-xs transition-colors"
              >
                ← Re-analyze
              </button>
              <button
                onClick={handleReset}
                className="px-3 py-1 bg-[var(--bg-card)] rounded-lg border border-gray-700 text-gray-400 hover:border-red-500/40 hover:text-red-400 text-xs transition-colors"
              >
                + New File
              </button>
            </div>
          </div>

          {/* TXN mode: centered single result */}
          {isTxnMode && (caseResult.total_events ?? 0) > 0 && (
            <div className="flex-1 overflow-y-auto">
              <div className="max-w-3xl mx-auto px-6 py-6">
                <TxnResult
                  data={{
                    found: true,
                    txn_id: caseResult.txn_id || "",
                    pn_status: caseResult.pn_status || "NOT_FOUND",
                    pn_timestamp: caseResult.pn_timestamp || null,
                    call_ids: caseResult.call_ids,
                    room_names: caseResult.room_names,
                    jids: [],
                    flow: caseResult.flow || null,
                    classification: caseResult.classification || null,
                    root_cause: caseResult.root_cause || null,
                    summary: caseResult.summary || null,
                    context_lines_count: caseResult.context_lines_count,
                    total_events: caseResult.total_events,
                    secondary_issues: caseResult.secondary_issues ?? [],
                    analysis_result: caseResult.analysis_result || null,
                    pn_phase_timings: caseResult.pn_phase_timings || null,
                  }}
                />
              </div>
            </div>
          )}

          {/* Time-range mode: sidebar + detail 2-panel */}
          {isTimeMode && (
            <div className="flex flex-1 min-h-0">

              {/* Sidebar: 420px, session list */}
              <div className="w-[420px] shrink-0 bg-[var(--bg-secondary)] border-r border-gray-700 flex flex-col min-h-0">
                {/* Stats header */}
                <div className="shrink-0 px-4 py-2.5 border-b border-gray-800 flex items-center gap-2 flex-wrap">
                  <span className="text-xs text-gray-500">{results.length} sessions</span>
                  {pnClearCount > 0 && (
                    <span className="text-[10px] px-1.5 py-0.5 rounded bg-emerald-500/10 text-emerald-300 border border-emerald-500/20">
                      ✓ {pnClearCount}
                    </span>
                  )}
                  {pnIssueCount > 0 && (
                    <span className="text-[10px] px-1.5 py-0.5 rounded bg-amber-500/10 text-amber-300 border border-amber-500/20">
                      ⚠ {pnIssueCount}
                    </span>
                  )}
                  {pnNotReceivedCount > 0 && (
                    <span className="text-[10px] px-1.5 py-0.5 rounded bg-red-500/10 text-red-300 border border-red-500/20">
                      ✗ {pnNotReceivedCount}
                    </span>
                  )}
                </div>
                {/* List */}
                <div className="flex-1 overflow-y-auto">
                  {results.map((r, i) => (
                    <SessionListItem
                      key={i}
                      result={r}
                      index={i}
                      isSelected={selectedResultIndex === i}
                      onClick={() => setSelectedResultIndex(i)}
                    />
                  ))}
                </div>
              </div>

              {/* Detail panel */}
              <div className="flex-1 overflow-y-auto bg-[var(--bg-primary)]">
                {results[selectedResultIndex] ? (
                  <div className="max-w-3xl mx-auto px-6 py-6">
                    <AnalysisResultCard
                      result={results[selectedResultIndex]}
                      index={selectedResultIndex}
                      detailMode
                    />
                  </div>
                ) : (
                  <div className="flex items-center justify-center h-full text-gray-600 text-sm">
                    Select a session from the list
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

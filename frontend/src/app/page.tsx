"use client";

import { useState } from "react";
import LogUploader from "@/components/LogUploader";
import AnalysisResultCard from "@/components/AnalysisResult";
import TxnResult from "@/components/TxnResult";
import UploadPreviewCard from "@/components/UploadPreviewCard";
import {
  AnalysisResult,
  TxnAnalysisResponse,
  AnalyzeCaseResponse,
  UploadPreviewResponse,
  analyzeCase,
  previewUpload,
} from "@/lib/api";

export default function Home() {
  const [loading, setLoading] = useState(false);
  const [caseResult, setCaseResult] = useState<AnalyzeCaseResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [fileName, setFileName] = useState<string | null>(null);
  const [startTime, setStartTime] = useState("");
  const [endTime, setEndTime] = useState("");
  const [txnId, setTxnId] = useState("");
  const [pendingFile, setPendingFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<UploadPreviewResponse | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);

  const handleFileSelect = async (file: File) => {
    setPendingFile(file);
    setFileName(file.name);
    setError(null);
    setCaseResult(null);
    setPreview(null);

    // Auto-preview
    setPreviewLoading(true);
    try {
      const prev = await previewUpload(file);
      setPreview(prev);
    } catch {
      // Preview failed silently — user can still analyze
    } finally {
      setPreviewLoading(false);
    }
  };

  const handleAnalyze = async () => {
    if (!pendingFile) {
      setError("Please upload a log file first.");
      return;
    }

    const hasTxn = txnId.trim().length > 0;
    const hasTime = startTime.trim().length > 0 || endTime.trim().length > 0;

    if (!hasTxn && !hasTime) {
      setError("Provide at least a txnId or a time range to scope the analysis.");
      return;
    }

    setLoading(true);
    setError(null);
    setCaseResult(null);

    try {
      const response = await analyzeCase(
        pendingFile,
        txnId.trim() || undefined,
        startTime.trim() || undefined,
        endTime.trim() || undefined
      );
      setCaseResult(response);

      if (!response.success) {
        setError(response.error || "Analysis failed.");
      } else if (response.mode === "txn" && response.total_events === 0) {
        setError(`txnId '${txnId}' not found in log file.`);
      } else if (response.mode === "time" && response.total_sessions === 0) {
        setError("No VoIP sessions found in the given time range.");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unknown error occurred.");
    } finally {
      setLoading(false);
    }
  };

  const results = caseResult?.results || [];
  const successCount = results.filter(
    (r) =>
      r.classification === "CALL_SUCCESS" ||
      r.classification === "NORMAL_USER_TERMINATION"
  ).length;
  const failCount = results.length - successCount;

  return (
    <main className="max-w-5xl mx-auto px-4 py-8">
      {/* Header */}
      <div className="text-center mb-10 relative">
        <a
          href="/history"
          className="absolute right-0 top-0 px-4 py-2 bg-[var(--bg-secondary)] border border-gray-700 rounded-lg text-sm text-gray-400 hover:border-blue-500/50 hover:text-blue-400 transition-colors"
        >
          📋 History
        </a>
        <h1 className="text-4xl font-bold bg-gradient-to-r from-blue-400 to-cyan-400 bg-clip-text text-transparent">
          PN_AI
        </h1>
        <p className="text-gray-400 mt-2 text-lg">
          VoIP PN Case Analyzer — Push Notification · XMPP · WebRTC
        </p>
      </div>

      {/* TXN ID Input */}
      <div className="mb-4 bg-cyan-500/5 rounded-xl border border-cyan-500/30 p-4">
        <div className="flex items-center gap-2 mb-3">
          <span className="text-sm font-semibold text-cyan-400 uppercase tracking-wider">
            🔍 Transaction ID
          </span>
        </div>
        <input
          type="text"
          placeholder="e.g. FBpdI-10, W3PYb-11, 649O78ku-58"
          value={txnId}
          onChange={(e) => setTxnId(e.target.value)}
          className="w-full px-4 py-3 bg-[var(--bg-primary)] border border-cyan-500/30 rounded-lg text-base text-gray-200 placeholder-gray-600 focus:border-cyan-400 focus:outline-none font-mono"
        />
        <p className="text-xs text-gray-600 mt-2">
          Enter the txnId from the PN push payload. The system will find all related events and trace the full call lifecycle.
        </p>
      </div>

      {/* Time Range Filter */}
      <div className="mb-4 bg-[var(--bg-secondary)] rounded-xl border border-gray-700 p-4">
        <div className="flex items-center gap-2 mb-3">
          <span className="text-sm font-semibold text-gray-400 uppercase tracking-wider">
            ⏱ Time Range Filter
          </span>
          <span className="text-xs text-gray-500">(optional)</span>
        </div>
        <div className="flex flex-wrap items-end gap-4">
          <div className="flex-1 min-w-[200px]">
            <label className="text-xs text-gray-500 mb-1 block">
              Start Time
            </label>
            <input
              type="text"
              placeholder="2026/04/17 20:06:00:000"
              value={startTime}
              onChange={(e) => setStartTime(e.target.value)}
              className="w-full px-3 py-2 bg-[var(--bg-primary)] border border-gray-600 rounded-lg text-sm text-gray-200 placeholder-gray-600 focus:border-blue-500 focus:outline-none"
            />
          </div>
          <div className="flex-1 min-w-[200px]">
            <label className="text-xs text-gray-500 mb-1 block">
              End Time
            </label>
            <input
              type="text"
              placeholder="2026/04/17 20:10:00:000"
              value={endTime}
              onChange={(e) => setEndTime(e.target.value)}
              className="w-full px-3 py-2 bg-[var(--bg-primary)] border border-gray-600 rounded-lg text-sm text-gray-200 placeholder-gray-600 focus:border-blue-500 focus:outline-none"
            />
          </div>
        </div>
      </div>

      {/* File Uploader */}
      <LogUploader onUpload={handleFileSelect} isLoading={loading || previewLoading} />

      {/* Preview Loading */}
      {previewLoading && (
        <div className="mt-4 flex items-center gap-2 text-sm text-gray-400">
          <svg className="animate-spin h-4 w-4 text-blue-400" viewBox="0 0 24 24">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
          </svg>
          Dosya taranıyor...
        </div>
      )}

      {/* Upload Preview Card */}
      {preview && !previewLoading && (
        <div className="mt-4">
          <UploadPreviewCard
            preview={preview}
            onAnalyze={handleAnalyze}
            isLoading={loading}
          />
        </div>
      )}

      {/* File selected but no preview */}
      {pendingFile && !preview && !previewLoading && !loading && (
        <div className="mt-3 flex items-center gap-2 text-sm text-gray-400">
          <span className="text-green-400">✓</span>
          <span>File ready: <span className="text-gray-200 font-mono">{pendingFile.name}</span></span>
        </div>
      )}

      {/* Analyze Button (fallback when no preview) */}
      {pendingFile && !preview && !previewLoading && (
        <div className="mt-6 flex justify-center">
          <button
            onClick={handleAnalyze}
            disabled={loading || !pendingFile}
            className="px-8 py-3.5 bg-gradient-to-r from-blue-600 to-cyan-600 hover:from-blue-500 hover:to-cyan-500 disabled:from-gray-700 disabled:to-gray-700 text-white text-lg font-bold rounded-xl shadow-lg transition-all disabled:cursor-not-allowed"
          >
            {loading ? "Analyzing..." : "🔍 Analyze Case"}
          </button>
        </div>
      )}

      {/* Mode Indicator */}
      {caseResult && caseResult.success && (
        <div className="mt-6 flex items-center justify-center gap-3 text-sm">
          <span className="px-3 py-1 rounded-full bg-blue-500/10 border border-blue-500/30 text-blue-400 font-semibold uppercase">
            Mode: {caseResult.mode}
          </span>
          {caseResult.history_id && (
            <span className="px-3 py-1 rounded-full bg-gray-500/10 border border-gray-600 text-gray-400">
              History #{caseResult.history_id}
            </span>
          )}
        </div>
      )}

      {/* Error */}
      {error && (
        <div className="mt-6 bg-red-500/10 border border-red-500/30 rounded-lg p-4">
          <p className="text-red-400">{error}</p>
        </div>
      )}

      {/* TXN Result (when mode is txn or combined) */}
      {caseResult && caseResult.success && (caseResult.mode === "txn" || caseResult.mode === "combined") && caseResult.total_events > 0 && (
        <div className="mt-8">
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
            }}
          />
        </div>
      )}

      {/* Time-range Results */}
      {results.length > 0 && (
        <div className="mt-8">
          <div className="flex items-center justify-between mb-6">
            <div>
              <h2 className="text-2xl font-bold text-gray-200">
                Analysis Results
              </h2>
              {fileName && (
                <p className="text-gray-500 text-sm mt-1">
                  File: {fileName}
                </p>
              )}
            </div>
            <div className="flex gap-4 text-sm">
              <div className="bg-[var(--bg-card)] rounded-lg px-4 py-2 border border-gray-700">
                <span className="text-gray-400">Sessions: </span>
                <span className="text-white font-bold">{results.length}</span>
              </div>
              <div className="bg-emerald-500/10 rounded-lg px-4 py-2 border border-emerald-500/30">
                <span className="text-emerald-400">Success: </span>
                <span className="text-emerald-300 font-bold">
                  {successCount}
                </span>
              </div>
              {failCount > 0 && (
                <div className="bg-red-500/10 rounded-lg px-4 py-2 border border-red-500/30">
                  <span className="text-red-400">Failed: </span>
                  <span className="text-red-300 font-bold">{failCount}</span>
                </div>
              )}
            </div>
          </div>

          {/* Result Cards */}
          <div className="space-y-4">
            {results.map((result, idx) => (
              <AnalysisResultCard key={idx} result={result} index={idx} />
            ))}
          </div>
        </div>
      )}
    </main>
  );
}

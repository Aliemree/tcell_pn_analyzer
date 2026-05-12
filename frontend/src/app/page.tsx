"use client";

import { useState } from "react";
import LogUploader from "@/components/LogUploader";
import AnalysisResultCard from "@/components/AnalysisResult";
import TxnResult from "@/components/TxnResult";
import UploadPreviewCard from "@/components/UploadPreviewCard";
import {
  AnalyzeCaseResponse,
  UploadPreviewResponse,
  analyzeCase,
  previewUpload,
  exportResults,
} from "@/lib/api";

type Step = "upload" | "configure" | "results";

function StepIndicator({ current }: { current: Step }) {
  const steps: { key: Step; label: string }[] = [
    { key: "upload", label: "Dosya Yükle" },
    { key: "configure", label: "Yapılandır" },
    { key: "results", label: "Sonuçlar" },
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
                  i < idx
                    ? "text-emerald-400"
                    : i === idx
                    ? "text-blue-400"
                    : "text-gray-600"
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
                    i === idx
                      ? "text-blue-400"
                      : i < idx
                      ? "text-emerald-400"
                      : "text-gray-600"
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

export default function Home() {
  const [step, setStep] = useState<Step>("upload");
  const [loading, setLoading] = useState(false);
  const [caseResult, setCaseResult] = useState<AnalyzeCaseResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [pendingFile, setPendingFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<UploadPreviewResponse | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [configureKey, setConfigureKey] = useState(0);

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
      // preview failed silently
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
          setError(`TxnID '${params.txnId}' bu log dosyasında bulunamadı.`);
        } else if (
          response.mode === "time" &&
          (response.total_sessions ?? 0) === 0
        ) {
          setError("Belirtilen zaman aralığında VoIP oturumu bulunamadı.");
        } else {
          setStep("results");
        }
      } else {
        setError(response.error || "Analiz başarısız.");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Bilinmeyen hata oluştu.");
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

  // Go back to configure keeping same file/preview
  const handleBackToConfigure = () => {
    setStep("configure");
    setCaseResult(null);
    setError(null);
    setConfigureKey((k) => k + 1); // force UploadPreviewCard remount → clears selectedTxnId
  };

  const results = caseResult?.results || [];
  const successCount = results.filter(
    (r) =>
      r.classification === "CALL_SUCCESS" ||
      r.classification === "NORMAL_USER_TERMINATION"
  ).length;
  const failCount = results.length - successCount;

  return (
    <div className="min-h-screen bg-[var(--bg-primary)]">
      <StepIndicator current={step} />

      <div className="max-w-4xl mx-auto px-4 py-8">
        {/* ──────────────── STEP 1: UPLOAD ──────────────── */}
        {step === "upload" && (
          <div className="space-y-8">
            <div className="text-center pt-6 pb-2">
              <div className="inline-flex items-center gap-3 mb-3">
                <span className="text-5xl">📡</span>
                <h1 className="text-4xl font-bold bg-gradient-to-r from-blue-400 to-cyan-400 bg-clip-text text-transparent">
                  NP_AI
                </h1>
              </div>
              <p className="text-gray-300 text-lg font-medium">
                VoIP Log Analiz Sistemi
              </p>
              <p className="text-gray-500 text-sm mt-1">
                Push Notification · XMPP · WebRTC · ICE · Çağrı Yaşam Döngüsü
              </p>
            </div>

            <div className="bg-[var(--bg-card)] rounded-2xl border border-gray-700 p-8">
              <div className="text-center mb-6">
                <h2 className="text-xl font-semibold text-gray-200">
                  Log dosyanızı yükleyin
                </h2>
                <p className="text-gray-500 text-sm mt-2">
                  Tek dosya{" "}
                  <span className="text-gray-400 font-mono">.txt</span> veya
                  birden fazla log içeren{" "}
                  <span className="text-gray-400 font-mono">.zip</span>{" "}
                  yükleyebilirsiniz
                </p>
              </div>
              <LogUploader
                onUpload={handleFileSelect}
                isLoading={previewLoading}
              />

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mt-8">
                {[
                  {
                    icon: "🔑",
                    title: "TxnID ile Analiz",
                    desc: "PN payload'ındaki işlem kimliğini girerek uçtan uca çağrı izleme",
                  },
                  {
                    icon: "⏱",
                    title: "Zaman Aralığı",
                    desc: "Belirli bir zaman dilimindeki tüm VoIP oturumlarını tara",
                  },
                  {
                    icon: "🤖",
                    title: "Otomatik Tespit",
                    desc: "Sistem TxnID, CallID ve oturum bilgilerini dosyadan otomatik bulur",
                  },
                ].map(({ icon, title, desc }) => (
                  <div
                    key={title}
                    className="bg-[var(--bg-primary)] rounded-xl border border-gray-700/60 p-4 text-center"
                  >
                    <div className="text-3xl mb-2">{icon}</div>
                    <div className="text-sm font-semibold text-gray-300">
                      {title}
                    </div>
                    <div className="text-xs text-gray-500 mt-1 leading-relaxed">
                      {desc}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* ─────────────── STEP 2: CONFIGURE ─────────────── */}
        {step === "configure" && (
          <div className="space-y-4">
            <div className="flex items-center gap-3">
              <button
                onClick={handleReset}
                className="text-gray-500 hover:text-gray-300 transition-colors text-sm flex items-center gap-1.5"
              >
                ← Geri
              </button>
              <div className="flex-1 h-px bg-gray-800" />
              <span className="text-xs text-gray-600 font-mono truncate max-w-[220px]">
                {pendingFile?.name}
              </span>
            </div>

            {previewLoading ? (
              <div className="bg-[var(--bg-card)] rounded-2xl border border-gray-700 p-16 flex flex-col items-center justify-center gap-4">
                <svg
                  className="animate-spin h-10 w-10 text-blue-400"
                  viewBox="0 0 24 24"
                >
                  <circle
                    className="opacity-25"
                    cx="12"
                    cy="12"
                    r="10"
                    stroke="currentColor"
                    strokeWidth="4"
                    fill="none"
                  />
                  <path
                    className="opacity-75"
                    fill="currentColor"
                    d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
                  />
                </svg>
                <div className="text-center">
                  <p className="text-gray-300 font-medium">
                    Dosya taranıyor...
                  </p>
                  <p className="text-gray-500 text-sm mt-1">
                    TxnID, CallID ve oturum bilgileri tespit ediliyor
                  </p>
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
                <p className="text-gray-400">
                  Dosya önizlemesi alınamadı, ancak analiz yapılabilir.
                </p>
                {error && <p className="text-red-400 text-sm">{error}</p>}
                <button
                  onClick={() => handleAnalyze({})}
                  disabled={loading}
                  className="px-6 py-3 bg-gradient-to-r from-blue-600 to-cyan-600 hover:from-blue-500 hover:to-cyan-500 disabled:from-gray-700 disabled:to-gray-700 text-white font-bold rounded-xl transition-all"
                >
                  {loading ? "Analiz ediliyor..." : "🔍 Analizi Başlat"}
                </button>
              </div>
            )}
          </div>
        )}

        {/* ──────────────── STEP 3: RESULTS ──────────────── */}
        {step === "results" && caseResult && (
          <div className="space-y-6">
            <div className="flex items-start justify-between gap-4">
              <div>
                <h2 className="text-xl font-bold text-gray-200">
                  Analiz Sonuçları
                </h2>
                <p className="text-gray-500 text-sm mt-1 font-mono">
                  {pendingFile?.name}
                </p>
              </div>
              <div className="flex items-center gap-2 shrink-0 flex-wrap justify-end">
                {caseResult.history_id && (
                  <span className="text-xs px-2.5 py-1 rounded-full bg-gray-700/60 text-gray-400 border border-gray-700">
                    #{caseResult.history_id}
                  </span>
                )}
                <span className="text-xs px-2.5 py-1 rounded-full bg-blue-500/10 border border-blue-500/30 text-blue-400 font-mono uppercase">
                  {caseResult.mode}
                </span>
                <button
                  onClick={handleBackToConfigure}
                  className="px-4 py-1.5 bg-[var(--bg-card)] rounded-lg border border-gray-700 text-gray-400 hover:border-blue-500/50 hover:text-blue-400 text-sm transition-colors"
                >
                  ← Farklı TxnID
                </button>
                <button
                  onClick={handleReset}
                  className="px-4 py-1.5 bg-[var(--bg-card)] rounded-lg border border-gray-700 text-gray-400 hover:border-red-500/50 hover:text-red-400 text-sm transition-colors"
                >
                  + Yeni Dosya
                </button>
              </div>
            </div>

            {/* TXN mode result */}
            {(caseResult.mode === "txn" || caseResult.mode === "combined") &&
              (caseResult.total_events ?? 0) > 0 && (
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
              )}

            {/* Time-range results */}
            {results.length > 0 && (
              <div className="space-y-4">
                <div className="flex items-center justify-between flex-wrap gap-3">
                  <div className="flex gap-2 text-sm flex-wrap">
                    <div className="bg-[var(--bg-card)] rounded-lg px-3 py-1.5 border border-gray-700">
                      <span className="text-gray-400">Oturum: </span>
                      <span className="text-white font-bold">
                        {results.length}
                      </span>
                    </div>
                    <div className="bg-emerald-500/10 rounded-lg px-3 py-1.5 border border-emerald-500/30">
                      <span className="text-emerald-400">Başarılı: </span>
                      <span className="text-emerald-300 font-bold">
                        {successCount}
                      </span>
                    </div>
                    {failCount > 0 && (
                      <div className="bg-red-500/10 rounded-lg px-3 py-1.5 border border-red-500/30">
                        <span className="text-red-400">Başarısız: </span>
                        <span className="text-red-300 font-bold">
                          {failCount}
                        </span>
                      </div>
                    )}
                  </div>
                  <div className="flex gap-2">
                    <button
                      onClick={() => exportResults(results, "csv")}
                      className="bg-[var(--bg-card)] rounded-lg px-3 py-1.5 border border-gray-700 text-gray-400 hover:border-blue-500/50 hover:text-blue-400 text-xs transition-colors"
                    >
                      📥 CSV
                    </button>
                    <button
                      onClick={() => exportResults(results, "json")}
                      className="bg-[var(--bg-card)] rounded-lg px-3 py-1.5 border border-gray-700 text-gray-400 hover:border-blue-500/50 hover:text-blue-400 text-xs transition-colors"
                    >
                      📥 JSON
                    </button>
                  </div>
                </div>
                {results.map((r, i) => (
                  <AnalysisResultCard key={i} result={r} index={i} />
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

"use client";

import { useState, useRef } from "react";
import { scanAll, scanCritical, FullScanResponse, CriticalScanResponse } from "@/lib/api";
import ClassificationBadge from "@/components/ClassificationBadge";
import SeverityBadge from "@/components/SeverityBadge";
import ConfidenceMeter from "@/components/ConfidenceMeter";

type ScanMode = "all" | "critical";

export default function ScanPage() {
  const [file, setFile] = useState<File | null>(null);
  const [mode, setMode] = useState<ScanMode>("all");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [fullResult, setFullResult] = useState<FullScanResponse | null>(null);
  const [criticalResult, setCriticalResult] = useState<CriticalScanResponse | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    const f = e.dataTransfer.files[0];
    if (f) setFile(f);
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (f) setFile(f);
  };

  const handleScan = async () => {
    if (!file) return;
    setLoading(true);
    setError(null);
    setFullResult(null);
    setCriticalResult(null);

    try {
      if (mode === "all") {
        const res = await scanAll(file);
        setFullResult(res);
      } else {
        const res = await scanCritical(file);
        setCriticalResult(res);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Tarama başarısız.");
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setFile(null);
    setFullResult(null);
    setCriticalResult(null);
    setError(null);
  };

  return (
    <main className="max-w-5xl mx-auto px-4 py-8">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-gray-100">🔬 Tam Dosya Tarama</h1>
        <p className="text-gray-500 text-sm mt-1">
          Log dosyasındaki tüm VoIP oturumlarını otomatik tarayıp raporlar.
        </p>
      </div>

      {/* Upload + Config */}
      {!fullResult && !criticalResult && (
        <div className="space-y-4">
          {/* File Drop Zone */}
          <div
            onDrop={handleDrop}
            onDragOver={(e) => e.preventDefault()}
            onClick={() => fileInputRef.current?.click()}
            className={`relative cursor-pointer rounded-2xl border-2 border-dashed p-10 text-center transition-colors ${
              file
                ? "border-emerald-500/40 bg-emerald-500/5"
                : "border-gray-600 bg-[var(--bg-card)] hover:border-blue-500/40"
            }`}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".txt,.log,.zip"
              onChange={handleFileChange}
              className="hidden"
            />
            {file ? (
              <div>
                <p className="text-3xl mb-2">✅</p>
                <p className="text-gray-200 font-semibold">{file.name}</p>
                <p className="text-xs text-gray-500 mt-1">{(file.size / 1024).toFixed(1)} KB • Dosya hazır</p>
              </div>
            ) : (
              <div>
                <p className="text-4xl mb-3">📂</p>
                <p className="text-gray-300 font-medium">Log dosyasını sürükleyin veya tıklayın</p>
                <p className="text-xs text-gray-500 mt-1">.txt, .log veya .zip</p>
              </div>
            )}
          </div>

          {/* Mode Selection */}
          <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-4">
            <p className="text-xs text-gray-500 uppercase tracking-wider font-semibold mb-3">Tarama Modu</p>
            <div className="grid grid-cols-2 gap-3">
              <button
                onClick={() => setMode("all")}
                className={`p-4 rounded-xl border text-left transition-colors ${
                  mode === "all"
                    ? "border-blue-500/50 bg-blue-500/10"
                    : "border-gray-700 bg-[var(--bg-primary)] hover:border-gray-600"
                }`}
              >
                <div className="text-lg mb-1">📊</div>
                <div className="text-sm font-semibold text-gray-200">Tam Tarama</div>
                <div className="text-xs text-gray-500 mt-1">Tüm oturumları analiz et, istatistik çıkar</div>
              </button>
              <button
                onClick={() => setMode("critical")}
                className={`p-4 rounded-xl border text-left transition-colors ${
                  mode === "critical"
                    ? "border-red-500/50 bg-red-500/10"
                    : "border-gray-700 bg-[var(--bg-primary)] hover:border-gray-600"
                }`}
              >
                <div className="text-lg mb-1">🚨</div>
                <div className="text-sm font-semibold text-gray-200">Kritik Vaka Tarama</div>
                <div className="text-xs text-gray-500 mt-1">Sadece kritik sorunları bul ve raporla</div>
              </button>
            </div>
          </div>

          {/* Action */}
          {error && (
            <div className="bg-red-500/10 border border-red-500/30 rounded-xl p-4">
              <p className="text-red-400 text-sm">{error}</p>
            </div>
          )}
          <button
            onClick={handleScan}
            disabled={!file || loading}
            className="w-full py-4 bg-gradient-to-r from-blue-600 to-cyan-600 hover:from-blue-500 hover:to-cyan-500 disabled:from-gray-700 disabled:to-gray-700 text-white text-base font-bold rounded-2xl shadow-lg transition-all disabled:cursor-not-allowed"
          >
            {loading ? (
              <span className="flex items-center justify-center gap-2">
                <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                </svg>
                Taranıyor...
              </span>
            ) : (
              `🔍 ${mode === "all" ? "Tam Taramayı" : "Kritik Taramayı"} Başlat`
            )}
          </button>
        </div>
      )}

      {/* ── Full Scan Results ── */}
      {fullResult && (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-bold text-gray-200">Tarama Sonuçları</h2>
            <button onClick={handleReset} className="px-4 py-2 bg-[var(--bg-card)] border border-gray-700 rounded-lg text-sm text-gray-400 hover:text-blue-400 hover:border-blue-500/50 transition-colors">
              + Yeni Tarama
            </button>
          </div>

          {/* Stats */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <StatCard label="Toplam Oturum" value={fullResult.detected_call_sessions} color="blue" />
            <StatCard label="Başarılı" value={fullResult.success_count} color="green" />
            <StatCard label="Başarısız" value={fullResult.failure_count} color="red" />
            <StatCard label="Başarı Oranı" value={fullResult.detected_call_sessions > 0 ? `${Math.round((fullResult.success_count / fullResult.detected_call_sessions) * 100)}%` : "—"} color="amber" />
          </div>

          {/* Root Cause Distribution */}
          {Object.keys(fullResult.root_cause_distribution).length > 0 && (
            <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-6">
              <h3 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-4">Kök Neden Dağılımı</h3>
              <div className="space-y-2">
                {Object.entries(fullResult.root_cause_distribution)
                  .sort(([, a], [, b]) => b - a)
                  .map(([cls, count]) => {
                    const pct = fullResult.detected_call_sessions > 0 ? (count / fullResult.detected_call_sessions) * 100 : 0;
                    return (
                      <div key={cls} className="flex items-center gap-3">
                        <div className="w-40 shrink-0">
                          <ClassificationBadge classification={cls} />
                        </div>
                        <div className="flex-1 bg-gray-800 rounded-full h-2 overflow-hidden">
                          <div className="h-full rounded-full bg-blue-500" style={{ width: `${pct}%` }} />
                        </div>
                        <span className="text-xs text-gray-400 font-mono w-8 text-right">{count}</span>
                      </div>
                    );
                  })}
              </div>
            </div>
          )}

          {/* Sessions Table */}
          {fullResult.sessions.length > 0 && (
            <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 overflow-hidden">
              <div className="px-5 py-3 border-b border-gray-700">
                <h3 className="text-sm font-semibold text-gray-400">Oturum Listesi ({fullResult.sessions.length})</h3>
              </div>
              <div className="divide-y divide-gray-700/50 max-h-[500px] overflow-y-auto">
                {fullResult.sessions.map((s, i) => (
                  <div key={i} className="px-5 py-3 flex items-center gap-4 hover:bg-white/5">
                    <span className="text-xs text-gray-600 font-mono w-6">{i + 1}</span>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-1">
                        <ClassificationBadge classification={s.classification} />
                        <SeverityBadge severity={s.severity} />
                        {s.is_critical && <span className="text-xs px-1.5 py-0.5 rounded bg-red-500/20 text-red-400 border border-red-500/30">KRİTİK</span>}
                      </div>
                      <div className="flex items-center gap-3 text-xs text-gray-500">
                        {s.start_time && <span>⏱ {s.start_time}</span>}
                        <span>📊 {s.event_count} event</span>
                      </div>
                    </div>
                    <div className="w-24">
                      <ConfidenceMeter score={s.confidence} size="sm" />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* ── Critical Scan Results ── */}
      {criticalResult && (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-bold text-gray-200">Kritik Vaka Tarama Sonuçları</h2>
            <button onClick={handleReset} className="px-4 py-2 bg-[var(--bg-card)] border border-gray-700 rounded-lg text-sm text-gray-400 hover:text-blue-400 hover:border-blue-500/50 transition-colors">
              + Yeni Tarama
            </button>
          </div>

          {/* Stats */}
          <div className="grid grid-cols-3 gap-3">
            <StatCard label="Toplam Oturum" value={criticalResult.total_sessions} color="blue" />
            <StatCard label="Kritik Vaka" value={criticalResult.critical_sessions} color="red" />
            <StatCard label="Kritik Oran" value={criticalResult.total_sessions > 0 ? `${Math.round((criticalResult.critical_sessions / criticalResult.total_sessions) * 100)}%` : "0%"} color="amber" />
          </div>

          {/* Top Issues */}
          {criticalResult.top_issues.length > 0 && (
            <div className="bg-red-500/5 border border-red-500/20 rounded-xl p-5">
              <h3 className="text-sm font-semibold text-red-400 mb-3">Tespit Edilen Sorunlar</h3>
              <ul className="space-y-1">
                {criticalResult.top_issues.map((issue, i) => (
                  <li key={i} className="flex items-start gap-2 text-sm text-red-300">
                    <span className="mt-0.5">🔴</span><span>{issue}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Grouped by Classification */}
          {Object.keys(criticalResult.grouped_by_classification).length > 0 && (
            <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-6">
              <h3 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-3">Sınıflandırmaya Göre</h3>
              <div className="grid grid-cols-2 md:grid-cols-3 gap-2">
                {Object.entries(criticalResult.grouped_by_classification).sort(([,a],[,b]) => b - a).map(([cls, count]) => (
                  <div key={cls} className="flex items-center justify-between bg-[var(--bg-primary)] rounded-lg border border-gray-700 px-3 py-2">
                    <span className="text-xs text-gray-300 truncate">{cls.replace(/_/g, " ")}</span>
                    <span className="text-sm font-bold text-gray-200 ml-2">{count}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Critical Cases List */}
          {criticalResult.critical_cases.length > 0 && (
            <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 overflow-hidden">
              <div className="px-5 py-3 border-b border-gray-700">
                <h3 className="text-sm font-semibold text-gray-400">Kritik Vakalar ({criticalResult.critical_cases.length})</h3>
              </div>
              <div className="divide-y divide-gray-700/50 max-h-[500px] overflow-y-auto">
                {criticalResult.critical_cases.map((c, i) => (
                  <div key={i} className="px-5 py-4 hover:bg-white/5">
                    <div className="flex items-center gap-2 mb-2">
                      <ClassificationBadge classification={c.classification} />
                      <SeverityBadge severity={c.severity} />
                      <span className="text-xs text-gray-500 font-mono">{c.case_id}</span>
                    </div>
                    <p className="text-sm text-gray-300 mb-2">{c.short_summary}</p>
                    <div className="flex items-center gap-3 text-xs text-gray-500">
                      <span>📊 {c.evidence_count} kanıt</span>
                      <span>🎯 Güven: {c.confidence.toFixed(0)}%</span>
                      {c.timestamp && <span>⏱ {c.timestamp}</span>}
                    </div>
                    {c.issue_codes.length > 0 && (
                      <div className="flex gap-1 mt-2 flex-wrap">
                        {c.issue_codes.map((code, j) => (
                          <span key={j} className="text-[10px] px-1.5 py-0.5 rounded bg-gray-700 text-gray-400">{code}</span>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </main>
  );
}

// ── Helpers ───────────────────────────────────────────────

function StatCard({ label, value, color }: { label: string; value: string | number; color: string }) {
  const colorMap: Record<string, string> = {
    blue: "border-blue-500/30 bg-blue-500/10 text-blue-400",
    green: "border-emerald-500/30 bg-emerald-500/10 text-emerald-400",
    red: "border-red-500/30 bg-red-500/10 text-red-400",
    amber: "border-amber-500/30 bg-amber-500/10 text-amber-400",
  };
  return (
    <div className={`rounded-xl border p-4 text-center ${colorMap[color] || colorMap.blue}`}>
      <div className="text-2xl font-black">{value}</div>
      <div className="text-xs opacity-70 mt-1">{label}</div>
    </div>
  );
}

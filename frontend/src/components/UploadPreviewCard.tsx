"use client";

import { useState, useMemo } from "react";
import { UploadPreviewResponse, FilePreviewInfo } from "@/lib/api";

// ──────────────────────────── Types ────────────────────────────

interface UploadPreviewCardProps {
  preview: UploadPreviewResponse;
  onAnalyze: (params: {
    txnId?: string;
    startTime?: string;
    endTime?: string;
  }) => void;
  isLoading: boolean;
  error?: string | null;
}

type AnalyzeMode = "txn" | "time";

// ──────────────────────────── Helpers ──────────────────────────

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function platformIcon(platform: string): string {
  if (platform === "android") return "🤖";
  if (platform === "ios") return "🍎";
  return "📄";
}

// ──────────────────────────── Sub-components ───────────────────

function StatCard({
  icon,
  label,
  value,
  highlight = false,
}: {
  icon: string;
  label: string;
  value: string | number;
  highlight?: boolean;
}) {
  return (
    <div
      className={`flex flex-col items-center justify-center rounded-xl border p-3 gap-0.5 ${
        highlight
          ? "bg-blue-500/10 border-blue-500/30"
          : "bg-[var(--bg-primary)] border-gray-700"
      }`}
    >
      <span className="text-lg">{icon}</span>
      <span
        className={`text-lg font-bold tabular-nums ${
          highlight ? "text-blue-300" : "text-gray-200"
        }`}
      >
        {typeof value === "number" ? value.toLocaleString() : value}
      </span>
      <span className="text-[11px] text-gray-500 text-center leading-tight">
        {label}
      </span>
    </div>
  );
}

function CategoryBar({
  label,
  count,
  total,
  color,
}: {
  label: string;
  count: number;
  total: number;
  color: string;
}) {
  const pct = total > 0 ? Math.min(100, (count / total) * 100) : 0;
  return (
    <div className="flex items-center gap-3">
      <span className="text-xs text-gray-500 w-16 text-right shrink-0">
        {label}
      </span>
      <div className="flex-1 bg-gray-800 rounded-full h-1.5 overflow-hidden">
        <div
          className={`h-full rounded-full ${color}`}
          style={{ width: `${Math.max(pct, pct > 0 ? 2 : 0)}%` }}
        />
      </div>
      <span className="text-xs text-gray-500 w-12 text-right font-mono shrink-0">
        {count.toLocaleString()}
      </span>
    </div>
  );
}

function TxnChip({
  txnId,
  selected,
  onClick,
}: {
  txnId: string;
  selected: boolean;
  onClick: () => void;
}) {
  return (
    <button
      onClick={onClick}
      title={`TxnID: ${txnId}`}
      className={`px-2.5 py-1 rounded-full text-xs font-mono border transition-all ${
        selected
          ? "bg-blue-500/30 border-blue-400 text-blue-200 ring-1 ring-blue-400"
          : "bg-[var(--bg-secondary)] border-gray-600 text-gray-400 hover:border-blue-500/60 hover:text-blue-400"
      }`}
    >
      {txnId}
    </button>
  );
}

// ZIP dosyası için accordion satırı
function FileAccordionRow({
  file,
  isOpen,
  onToggle,
  selectedTxnId,
  onSelect,
  searchQuery,
}: {
  file: FilePreviewInfo;
  isOpen: boolean;
  onToggle: () => void;
  selectedTxnId: string;
  onSelect: (tid: string) => void;
  searchQuery: string;
}) {
  if (!file.is_supported) return null;

  const txnIds = file.detected_txn_ids ?? [];
  const filtered = searchQuery
    ? txnIds.filter((t) =>
        t.toLowerCase().includes(searchQuery.toLowerCase())
      )
    : txnIds;

  const hasMatch = filtered.length > 0;
  const hasSelected = txnIds.includes(selectedTxnId);

  // Don't render if search active and no match
  if (searchQuery && !hasMatch) return null;

  const shortName = file.filename.split("/").pop() || file.filename;

  return (
    <div
      className={`rounded-lg border transition-colors ${
        hasSelected
          ? "border-blue-500/40 bg-blue-500/5"
          : "border-gray-700 bg-[var(--bg-primary)]"
      }`}
    >
      {/* File header — click to expand */}
      <button
        onClick={onToggle}
        className="w-full flex items-center gap-2 px-3 py-2.5 text-left"
      >
        <span className="text-sm shrink-0">
          {platformIcon(file.detected_platform || "unknown")}
        </span>
        <span className="text-xs font-mono text-gray-300 flex-1 truncate">
          {shortName}
        </span>
        {hasSelected && (
          <span className="shrink-0 text-xs font-mono text-blue-300 bg-blue-500/20 border border-blue-500/30 px-2 py-0.5 rounded-full truncate max-w-[120px]">
            {selectedTxnId}
          </span>
        )}
        <span className="text-xs text-gray-600 shrink-0 ml-1">
          {txnIds.length} txn
        </span>
        <span
          className={`text-gray-500 text-sm transition-transform shrink-0 ${
            isOpen ? "rotate-90" : ""
          }`}
        >
          ›
        </span>
      </button>

      {/* Expanded chips */}
      {isOpen && (
        <div className="px-3 pb-3 pt-1 border-t border-gray-700/50">
          {filtered.length > 0 ? (
            <div className="flex flex-wrap gap-1.5">
              {filtered.map((tid) => (
                <TxnChip
                  key={tid}
                  txnId={tid}
                  selected={selectedTxnId === tid}
                  onClick={() => onSelect(tid)}
                />
              ))}
            </div>
          ) : (
            <p className="text-xs text-gray-600 italic">Eşleşen TxnID yok</p>
          )}
        </div>
      )}
    </div>
  );
}

// ──────────────────────────── Main Component ───────────────────

export default function UploadPreviewCard({
  preview,
  onAnalyze,
  isLoading,
  error,
}: UploadPreviewCardProps) {
  const [mode, setMode] = useState<AnalyzeMode>("txn");
  const [selectedTxnId, setSelectedTxnId] = useState("");
  const [txnSearch, setTxnSearch] = useState("");
  const [startTime, setStartTime] = useState("");
  const [endTime, setEndTime] = useState("");
  const [expandedFiles, setExpandedFiles] = useState<Set<string>>(() => {
    // Default: expand first file that has txnIds
    if (preview.is_zip && preview.files) {
      const first = preview.files.find((f) => (f.detected_txn_ids ?? []).length > 0);
      if (first) return new Set([first.filename]);
    }
    return new Set();
  });
  const [showDetails, setShowDetails] = useState(false);

  // Error state
  if (!preview.success && preview.error) {
    return (
      <div className="bg-red-500/10 border border-red-500/30 rounded-2xl p-6">
        <h3 className="text-lg font-bold text-red-400 mb-2">
          ⚠️ Dosya Hatası
        </h3>
        <p className="text-gray-300">{preview.error}</p>
      </div>
    );
  }

  // TxnID counts
  const singleFileTxnIds = !preview.is_zip ? (preview.detected_txn_ids ?? []) : [];
  const allZipTxnIds = preview.is_zip
    ? preview.files.flatMap((f) => f.detected_txn_ids ?? [])
    : [];
  const totalTxnCount = preview.is_zip ? allZipTxnIds.length : singleFileTxnIds.length;
  const hasAnyTxnIds = totalTxnCount > 0;

  const totalCategoryLines =
    preview.pn_related_lines_count +
    preview.xmpp_related_lines_count +
    preview.ice_related_lines_count +
    preview.crash_related_lines_count +
    preview.network_related_lines_count +
    preview.call_related_lines_count;

  // Filtered single-file chips
  const filteredSingleTxnIds = useMemo(() => {
    if (!txnSearch) return singleFileTxnIds;
    return singleFileTxnIds.filter((t) =>
      t.toLowerCase().includes(txnSearch.toLowerCase())
    );
  }, [singleFileTxnIds, txnSearch]);

  const toggleFile = (filename: string) => {
    setExpandedFiles((prev) => {
      const next = new Set(prev);
      if (next.has(filename)) next.delete(filename);
      else next.add(filename);
      return next;
    });
  };

  const handleSelectTxn = (tid: string) => {
    setSelectedTxnId((prev) => (prev === tid ? "" : tid));
  };

  const handleAnalyze = () => {
    if (mode === "txn") {
      onAnalyze({ txnId: selectedTxnId || undefined });
    } else {
      onAnalyze({
        startTime: startTime.trim() || undefined,
        endTime: endTime.trim() || undefined,
      });
    }
  };

  const canAnalyze =
    !isLoading &&
    (mode === "txn"
      ? !!selectedTxnId || preview.possible_call_sessions_count > 0
      : true);

  // Platform label
  const platformLabel =
    preview.detected_platform === "android"
      ? "🤖 Android"
      : preview.detected_platform === "ios"
      ? "🍎 iOS"
      : preview.detected_platform === "mixed"
      ? "🔀 Mixed"
      : "📄 Log";

  return (
    <div className="space-y-4">
      {/* ── Dosya Özeti ── */}
      <div className="bg-[var(--bg-card)] rounded-2xl border border-gray-700 p-5">
        {/* Header */}
        <div className="flex items-center justify-between mb-4">
          <div>
            <p className="text-xs text-gray-500 uppercase tracking-wider font-semibold mb-0.5">
              Dosya Özeti
            </p>
            <p className="text-sm font-mono text-gray-200 truncate max-w-[280px]">
              {preview.uploaded_filename}
            </p>
          </div>
          <span className="text-sm font-semibold text-gray-400 bg-[var(--bg-primary)] border border-gray-700 px-3 py-1.5 rounded-full">
            {platformLabel}
          </span>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-3 sm:grid-cols-6 gap-2">
          <StatCard
            icon="📦"
            label="Boyut"
            value={formatBytes(preview.total_size_bytes)}
          />
          <StatCard
            icon="📝"
            label="Satır"
            value={preview.estimated_line_count}
          />
          <StatCard
            icon="📞"
            label="Çağrı"
            value={preview.possible_call_sessions_count}
            highlight={preview.possible_call_sessions_count > 0}
          />
          <StatCard
            icon="🔑"
            label="TxnID"
            value={preview.detected_txn_ids_count}
            highlight={preview.detected_txn_ids_count > 0}
          />
          <StatCard
            icon="📱"
            label="CallID"
            value={preview.detected_call_ids_count}
          />
          <StatCard
            icon="🏠"
            label="Room"
            value={preview.detected_room_names_count}
          />
        </div>

        {/* Time range */}
        {(preview.min_timestamp || preview.max_timestamp) && (
          <div className="mt-3 flex items-center gap-2 text-xs text-gray-500 bg-[var(--bg-primary)] rounded-lg px-3 py-2 border border-gray-700/60">
            <span>⏱</span>
            <span className="font-mono text-gray-400">
              {preview.min_timestamp || "?"}
            </span>
            <span>→</span>
            <span className="font-mono text-gray-400">
              {preview.max_timestamp || "?"}
            </span>
          </div>
        )}

        {/* ZIP files count */}
        {preview.is_zip && (
          <div className="mt-2 text-xs text-gray-500">
            {preview.supported_files_count} dosya destekleniyor /{" "}
            {preview.total_files_detected} toplam
          </div>
        )}
      </div>

      {/* ── Analiz Modu ── */}
      <div className="bg-[var(--bg-card)] rounded-2xl border border-gray-700 overflow-hidden">
        {/* Mode tabs */}
        <div className="flex border-b border-gray-700">
          <button
            onClick={() => setMode("txn")}
            className={`flex-1 py-3 text-sm font-semibold transition-colors ${
              mode === "txn"
                ? "bg-blue-500/10 text-blue-400 border-b-2 border-blue-400"
                : "text-gray-500 hover:text-gray-300 hover:bg-gray-800/40"
            }`}
          >
            🔑 TxnID ile Analiz
          </button>
          <button
            onClick={() => setMode("time")}
            className={`flex-1 py-3 text-sm font-semibold transition-colors ${
              mode === "time"
                ? "bg-purple-500/10 text-purple-400 border-b-2 border-purple-400"
                : "text-gray-500 hover:text-gray-300 hover:bg-gray-800/40"
            }`}
          >
            ⏱ Zaman Aralığı
          </button>
        </div>

        <div className="p-5 space-y-4">
          {/* ── TXN MODE ── */}
          {mode === "txn" && (
            <>
              {hasAnyTxnIds ? (
                <>
                  {/* Selected badge */}
                  {selectedTxnId ? (
                    <div className="flex items-center justify-between bg-blue-500/10 border border-blue-500/30 rounded-xl px-4 py-2.5">
                      <div className="flex items-center gap-2">
                        <span className="text-blue-400 text-sm">✓ Seçili:</span>
                        <span className="font-mono text-blue-200 text-sm font-semibold">
                          {selectedTxnId}
                        </span>
                      </div>
                      <button
                        onClick={() => setSelectedTxnId("")}
                        className="text-gray-500 hover:text-red-400 transition-colors text-xs px-2 py-1 rounded hover:bg-red-500/10"
                      >
                        ✕ Seçimi kaldır
                      </button>
                    </div>
                  ) : (
                    <p className="text-sm text-gray-500">
                      Analiz etmek istediğiniz TxnID&apos;yi seçin:
                    </p>
                  )}

                  {/* Search box (show when > 5 total txnIds) */}
                  {totalTxnCount > 5 && (
                    <div className="relative">
                      <span className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500 text-sm">
                        🔍
                      </span>
                      <input
                        type="text"
                        placeholder="TxnID ara..."
                        value={txnSearch}
                        onChange={(e) => setTxnSearch(e.target.value)}
                        className="w-full pl-8 pr-3 py-2 bg-[var(--bg-primary)] border border-gray-600 rounded-lg text-sm text-gray-200 placeholder-gray-600 focus:border-blue-500/60 focus:outline-none font-mono"
                      />
                      {txnSearch && (
                        <button
                          onClick={() => setTxnSearch("")}
                          className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-500 hover:text-gray-300"
                        >
                          ✕
                        </button>
                      )}
                    </div>
                  )}

                  {/* Single file: chips */}
                  {!preview.is_zip && (
                    <div className="flex flex-wrap gap-1.5 max-h-48 overflow-y-auto">
                      {filteredSingleTxnIds.length > 0 ? (
                        filteredSingleTxnIds.map((tid) => (
                          <TxnChip
                            key={tid}
                            txnId={tid}
                            selected={selectedTxnId === tid}
                            onClick={() => handleSelectTxn(tid)}
                          />
                        ))
                      ) : (
                        <p className="text-xs text-gray-600 italic">
                          Eşleşen TxnID yok
                        </p>
                      )}
                    </div>
                  )}

                  {/* ZIP: accordion */}
                  {preview.is_zip && (
                    <div className="space-y-2 max-h-80 overflow-y-auto pr-1">
                      {preview.files.map((f, i) => (
                        <FileAccordionRow
                          key={i}
                          file={f}
                          isOpen={expandedFiles.has(f.filename)}
                          onToggle={() => toggleFile(f.filename)}
                          selectedTxnId={selectedTxnId}
                          onSelect={handleSelectTxn}
                          searchQuery={txnSearch}
                        />
                      ))}
                    </div>
                  )}

                  {/* Manual input fallback */}
                  <div className="border-t border-gray-700/50 pt-3">
                    <p className="text-xs text-gray-600 mb-1.5">
                      Listede yoksa manuel girin:
                    </p>
                    <input
                      type="text"
                      placeholder="örn. FBpdI-10"
                      value={
                        selectedTxnId &&
                        !singleFileTxnIds.includes(selectedTxnId) &&
                        !allZipTxnIds.includes(selectedTxnId)
                          ? selectedTxnId
                          : ""
                      }
                      onChange={(e) => setSelectedTxnId(e.target.value)}
                      className="w-full px-3 py-2 bg-[var(--bg-primary)] border border-gray-700 rounded-lg text-sm text-gray-200 placeholder-gray-600 focus:border-blue-500/60 focus:outline-none font-mono"
                    />
                  </div>
                </>
              ) : (
                /* No TxnIds detected */
                <div className="space-y-3">
                  <div className="bg-amber-500/10 border border-amber-500/20 rounded-xl px-4 py-3">
                    <p className="text-sm text-amber-300">
                      ⚠️ Bu dosyada TxnID tespit edilemedi. TxnID&apos;yi manuel
                      girebilir veya Zaman Aralığı sekmesini kullanabilirsiniz.
                    </p>
                  </div>
                  <input
                    type="text"
                    placeholder="TxnID manuel girin (örn. FBpdI-10)"
                    value={selectedTxnId}
                    onChange={(e) => setSelectedTxnId(e.target.value)}
                    className="w-full px-3 py-2.5 bg-[var(--bg-primary)] border border-gray-700 rounded-lg text-sm text-gray-200 placeholder-gray-600 focus:border-blue-500/60 focus:outline-none font-mono"
                  />
                </div>
              )}
            </>
          )}

          {/* ── TIME MODE ── */}
          {mode === "time" && (
            <div className="space-y-4">
              <p className="text-sm text-gray-500">
                Belirtilen zaman aralığındaki tüm VoIP oturumları analiz
                edilecektir.
              </p>
              {(preview.min_timestamp || preview.max_timestamp) && (
                <div className="text-xs text-gray-600 bg-[var(--bg-primary)] border border-gray-700 rounded-lg px-3 py-2">
                  Log aralığı:{" "}
                  <span className="font-mono text-gray-500">
                    {preview.min_timestamp}
                  </span>{" "}
                  →{" "}
                  <span className="font-mono text-gray-500">
                    {preview.max_timestamp}
                  </span>
                </div>
              )}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="text-xs text-gray-500 mb-1.5 block font-medium">
                    Başlangıç Zamanı
                  </label>
                  <input
                    type="text"
                    placeholder="2026/04/17 20:06:00:000"
                    value={startTime}
                    onChange={(e) => setStartTime(e.target.value)}
                    className="w-full px-3 py-2.5 bg-[var(--bg-primary)] border border-gray-700 rounded-lg text-sm text-gray-200 placeholder-gray-600 focus:border-purple-500/60 focus:outline-none font-mono"
                  />
                </div>
                <div>
                  <label className="text-xs text-gray-500 mb-1.5 block font-medium">
                    Bitiş Zamanı
                  </label>
                  <input
                    type="text"
                    placeholder="2026/04/17 20:10:00:000"
                    value={endTime}
                    onChange={(e) => setEndTime(e.target.value)}
                    className="w-full px-3 py-2.5 bg-[var(--bg-primary)] border border-gray-700 rounded-lg text-sm text-gray-200 placeholder-gray-600 focus:border-purple-500/60 focus:outline-none font-mono"
                  />
                </div>
              </div>
              <p className="text-xs text-gray-600">
                Her iki alan boş bırakılırsa tüm log taranır (yavaş olabilir).
              </p>
            </div>
          )}
        </div>
      </div>

      {/* ── Detaylar (katlanabilir) ── */}
      <div className="bg-[var(--bg-card)] rounded-2xl border border-gray-700 overflow-hidden">
        <button
          onClick={() => setShowDetails((v) => !v)}
          className="w-full flex items-center justify-between px-5 py-3.5 text-sm text-gray-400 hover:text-gray-200 transition-colors"
        >
          <span className="font-medium">📊 Detaylar & İçerik Dağılımı</span>
          <span
            className={`transition-transform text-gray-600 ${
              showDetails ? "rotate-90" : ""
            }`}
          >
            ›
          </span>
        </button>

        {showDetails && (
          <div className="px-5 pb-5 space-y-4 border-t border-gray-700">
            {/* Category distribution */}
            {totalCategoryLines > 0 && (
              <div className="space-y-2 pt-4">
                <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider">
                  İçerik Dağılımı
                </p>
                <div className="space-y-2">
                  <CategoryBar
                    label="PN"
                    count={preview.pn_related_lines_count}
                    total={preview.estimated_line_count}
                    color="bg-purple-500"
                  />
                  <CategoryBar
                    label="XMPP"
                    count={preview.xmpp_related_lines_count}
                    total={preview.estimated_line_count}
                    color="bg-blue-500"
                  />
                  <CategoryBar
                    label="Çağrı"
                    count={preview.call_related_lines_count}
                    total={preview.estimated_line_count}
                    color="bg-emerald-500"
                  />
                  <CategoryBar
                    label="ICE"
                    count={preview.ice_related_lines_count}
                    total={preview.estimated_line_count}
                    color="bg-red-500"
                  />
                  <CategoryBar
                    label="Network"
                    count={preview.network_related_lines_count}
                    total={preview.estimated_line_count}
                    color="bg-gray-500"
                  />
                  <CategoryBar
                    label="Crash"
                    count={preview.crash_related_lines_count}
                    total={preview.estimated_line_count}
                    color="bg-orange-500"
                  />
                </div>
              </div>
            )}

            {/* ZIP file list */}
            {preview.is_zip && preview.files.length > 0 && (
              <div className="space-y-2">
                <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider">
                  ZIP İçeriği
                </p>
                <div className="space-y-1">
                  {preview.files.map((f, i) => (
                    <div
                      key={i}
                      className={`flex items-center justify-between text-xs px-3 py-1.5 rounded-lg ${
                        f.is_supported
                          ? "bg-[var(--bg-primary)] text-gray-300"
                          : "bg-red-500/5 text-gray-500"
                      }`}
                    >
                      <div className="flex items-center gap-1.5 truncate flex-1">
                        <span>
                          {f.detected_platform === "android"
                            ? "🤖"
                            : f.detected_platform === "ios"
                            ? "🍎"
                            : "📄"}
                        </span>
                        <span className="font-mono truncate">{f.filename}</span>
                      </div>
                      <span className="ml-2 text-gray-500 shrink-0">
                        {f.is_supported
                          ? `${f.estimated_line_count.toLocaleString()} satır`
                          : f.skip_reason || "desteklenmiyor"}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Warnings */}
            {preview.parse_warnings.length > 0 && (
              <div className="bg-yellow-500/10 border border-yellow-500/30 rounded-xl p-3">
                <p className="text-xs font-semibold text-yellow-400 mb-1">
                  ⚠️ Uyarılar
                </p>
                <ul className="text-xs text-yellow-300/80 space-y-1">
                  {preview.parse_warnings.map((w, i) => (
                    <li key={i}>• {w}</li>
                  ))}
                </ul>
              </div>
            )}

            {preview.corrupted_files_count > 0 && (
              <div className="bg-red-500/10 border border-red-500/30 rounded-xl p-3">
                <p className="text-xs text-red-300">
                  ⛔ {preview.corrupted_files_count} dosya bozuk veya okunamaz
                  — analiz dışı bırakıldı.
                </p>
              </div>
            )}
          </div>
        )}
      </div>

      {/* PII warning (always visible) */}
      {preview.pii_detected && (
        <div className="bg-orange-500/10 border border-orange-500/30 rounded-xl px-4 py-3">
          <p className="text-xs text-orange-300">
            🔒 Kişisel veri (PII) tespit edildi. Analiz sonuçlarında hassas
            bilgiler maskelenecektir.
          </p>
        </div>
      )}

      {/* Error */}
      {error && (
        <div className="bg-red-500/10 border border-red-500/30 rounded-xl px-4 py-3">
          <p className="text-sm text-red-400">{error}</p>
        </div>
      )}

      {/* ── Analyze Button ── */}
      <button
        onClick={handleAnalyze}
        disabled={!canAnalyze}
        className="w-full py-4 bg-gradient-to-r from-blue-600 to-cyan-600 hover:from-blue-500 hover:to-cyan-500 disabled:from-gray-700 disabled:to-gray-700 text-white text-base font-bold rounded-2xl shadow-lg transition-all disabled:cursor-not-allowed"
      >
        {isLoading ? (
          <span className="flex items-center justify-center gap-2">
            <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24">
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
            Analiz ediliyor...
          </span>
        ) : mode === "txn" ? (
          selectedTxnId
            ? `🔍 Analizi Başlat — ${selectedTxnId}`
            : preview.possible_call_sessions_count > 0
            ? "🔍 Analizi Başlat (tüm oturumlar)"
            : "⚠️ TxnID seçin veya girin"
        ) : (
          "🔍 Zaman Aralığını Analiz Et"
        )}
      </button>
    </div>
  );
}

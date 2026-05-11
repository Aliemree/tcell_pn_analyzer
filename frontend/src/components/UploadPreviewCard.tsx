"use client";

import { UploadPreviewResponse } from "@/lib/api";

interface UploadPreviewCardProps {
  preview: UploadPreviewResponse;
  onAnalyze: () => void;
  isLoading: boolean;
}

function StatCard({
  label,
  value,
  icon,
  color = "text-gray-200",
}: {
  label: string;
  value: string | number;
  icon: string;
  color?: string;
}) {
  return (
    <div className="bg-[var(--bg-primary)] rounded-lg p-3 border border-gray-700 text-center min-w-[100px]">
      <div className="text-lg mb-1">{icon}</div>
      <div className={`text-lg font-bold ${color}`}>{value}</div>
      <div className="text-xs text-gray-500 mt-1">{label}</div>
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
      <span className="text-xs text-gray-400 w-20 text-right">{label}</span>
      <div className="flex-1 bg-gray-800 rounded-full h-2 overflow-hidden">
        <div
          className={`h-full rounded-full ${color}`}
          style={{ width: `${Math.max(pct, pct > 0 ? 2 : 0)}%` }}
        />
      </div>
      <span className="text-xs text-gray-400 w-12 text-right font-mono">
        {count}
      </span>
    </div>
  );
}

function PlatformBadge({ platform, confidence }: { platform: string; confidence: number }) {
  const config: Record<string, { icon: string; label: string; color: string }> = {
    android: { icon: "🤖", label: "Android", color: "text-green-400 border-green-500/30 bg-green-500/10" },
    ios: { icon: "🍎", label: "iOS", color: "text-blue-400 border-blue-500/30 bg-blue-500/10" },
    mixed: { icon: "🔀", label: "Mixed", color: "text-yellow-400 border-yellow-500/30 bg-yellow-500/10" },
    unknown: { icon: "❓", label: "Unknown", color: "text-gray-400 border-gray-500/30 bg-gray-500/10" },
  };
  const c = config[platform] || config.unknown;
  return (
    <span className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full border text-sm font-semibold ${c.color}`}>
      {c.icon} {c.label}
      <span className="text-xs opacity-70">({confidence}%)</span>
    </span>
  );
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export default function UploadPreviewCard({
  preview,
  onAnalyze,
  isLoading,
}: UploadPreviewCardProps) {
  if (!preview.success && preview.error) {
    return (
      <div className="bg-red-500/10 border border-red-500/30 rounded-xl p-6">
        <h3 className="text-lg font-bold text-red-400 mb-2">⚠️ Dosya Hatası</h3>
        <p className="text-gray-300">{preview.error}</p>
      </div>
    );
  }

  const totalCategoryLines =
    preview.pn_related_lines_count +
    preview.xmpp_related_lines_count +
    preview.ice_related_lines_count +
    preview.crash_related_lines_count +
    preview.network_related_lines_count +
    preview.call_related_lines_count;

  return (
    <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-6 space-y-5">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <h3 className="text-lg font-bold text-gray-200 flex items-center gap-2">
            📋 Dosya Önizleme
          </h3>
          <p className="text-sm text-gray-400 mt-1 font-mono">
            {preview.uploaded_filename}
          </p>
        </div>
        <PlatformBadge
          platform={preview.detected_platform || "unknown"}
          confidence={preview.platform_confidence}
        />
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-6 gap-3">
        <StatCard
          icon="📄"
          label="Boyut"
          value={formatBytes(preview.total_size_bytes)}
        />
        <StatCard
          icon="📝"
          label="Satır"
          value={preview.estimated_line_count.toLocaleString()}
        />
        <StatCard
          icon="📞"
          label="Çağrı Oturumu"
          value={preview.possible_call_sessions_count}
          color={preview.possible_call_sessions_count > 0 ? "text-emerald-400" : "text-gray-500"}
        />
        <StatCard
          icon="🔑"
          label="TxnID"
          value={preview.detected_txn_ids_count}
          color={preview.detected_txn_ids_count > 0 ? "text-blue-400" : "text-gray-500"}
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

      {/* Time Range */}
      {(preview.min_timestamp || preview.max_timestamp) && (
        <div className="flex items-center gap-3 text-sm text-gray-400 bg-[var(--bg-primary)] rounded-lg px-4 py-2 border border-gray-700">
          <span>⏱</span>
          <span className="font-mono text-gray-300">{preview.min_timestamp || "?"}</span>
          <span>→</span>
          <span className="font-mono text-gray-300">{preview.max_timestamp || "?"}</span>
        </div>
      )}

      {/* Category Distribution */}
      {totalCategoryLines > 0 && (
        <div className="space-y-2">
          <h4 className="text-sm font-semibold text-gray-400">İçerik Dağılımı</h4>
          <div className="space-y-1.5">
            <CategoryBar label="PN" count={preview.pn_related_lines_count} total={preview.estimated_line_count} color="bg-purple-500" />
            <CategoryBar label="XMPP" count={preview.xmpp_related_lines_count} total={preview.estimated_line_count} color="bg-blue-500" />
            <CategoryBar label="Çağrı" count={preview.call_related_lines_count} total={preview.estimated_line_count} color="bg-green-500" />
            <CategoryBar label="ICE" count={preview.ice_related_lines_count} total={preview.estimated_line_count} color="bg-red-500" />
            <CategoryBar label="Network" count={preview.network_related_lines_count} total={preview.estimated_line_count} color="bg-gray-500" />
            <CategoryBar label="Crash" count={preview.crash_related_lines_count} total={preview.estimated_line_count} color="bg-orange-500" />
          </div>
        </div>
      )}

      {/* Zip File Details */}
      {preview.is_zip && preview.files.length > 0 && (
        <div className="space-y-2">
          <h4 className="text-sm font-semibold text-gray-400">
            ZIP İçeriği ({preview.supported_files_count} desteklenen / {preview.total_files_detected} toplam)
          </h4>
          <div className="space-y-1 max-h-40 overflow-y-auto">
            {preview.files.map((f, i) => (
              <div
                key={i}
                className={`flex items-center justify-between text-xs px-3 py-1.5 rounded ${
                  f.is_supported
                    ? "bg-[var(--bg-primary)] text-gray-300"
                    : "bg-red-500/5 text-gray-500"
                }`}
              >
                <span className="font-mono truncate flex-1">{f.filename}</span>
                <span className="ml-2 text-gray-500">
                  {f.is_supported ? (
                    <>
                      {f.detected_platform && (
                        <span className="mr-2">{f.detected_platform === "android" ? "🤖" : "🍎"}</span>
                      )}
                      {f.estimated_line_count.toLocaleString()} satır
                    </>
                  ) : (
                    <span className="text-red-400">{f.skip_reason || "desteklenmiyor"}</span>
                  )}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Warnings */}
      {preview.parse_warnings.length > 0 && (
        <div className="bg-yellow-500/10 border border-yellow-500/30 rounded-lg p-3">
          <h4 className="text-sm font-semibold text-yellow-400 mb-1">⚠️ Uyarılar</h4>
          <ul className="text-xs text-yellow-300/80 space-y-1">
            {preview.parse_warnings.map((w, i) => (
              <li key={i}>• {w}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Corrupted files warning */}
      {preview.corrupted_files_count > 0 && (
        <div className="bg-red-500/10 border border-red-500/30 rounded-lg p-3">
          <p className="text-xs text-red-300">
            ⛔ {preview.corrupted_files_count} dosya bozuk veya okunamaz durumda — analiz dışı bırakıldı.
          </p>
        </div>
      )}

      {/* PII Warning */}
      {preview.pii_detected && (
        <div className="bg-orange-500/10 border border-orange-500/30 rounded-lg p-3">
          <p className="text-xs text-orange-300">
            🔒 Kişisel veri (PII) tespit edildi. Analiz sonuçlarında hassas bilgiler maskelenecektir.
          </p>
        </div>
      )}

      {/* Analyze Button */}
      <div className="pt-2">
        <button
          onClick={onAnalyze}
          disabled={isLoading || preview.possible_call_sessions_count === 0}
          className="w-full px-6 py-3 bg-gradient-to-r from-blue-600 to-cyan-600 hover:from-blue-500 hover:to-cyan-500 disabled:from-gray-700 disabled:to-gray-700 text-white text-base font-bold rounded-xl shadow-lg transition-all disabled:cursor-not-allowed"
        >
          {isLoading
            ? "Analiz ediliyor..."
            : preview.possible_call_sessions_count > 0
            ? `🔍 Analizi Başlat (${preview.possible_call_sessions_count} olası oturum)`
            : "Çağrı verisi bulunamadı"}
        </button>
      </div>
    </div>
  );
}

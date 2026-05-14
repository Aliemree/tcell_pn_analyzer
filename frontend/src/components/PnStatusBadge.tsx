"use client";

type PnState = "RECEIVED" | "INFERRED" | "NOT_FOUND" | "UNKNOWN" | string;

interface PnStatusBadgeProps {
  status: PnState;
  timestamp?: string | null;
  compact?: boolean;
}

export default function PnStatusBadge({
  status,
  timestamp,
  compact = false,
}: PnStatusBadgeProps) {
  const s = status?.toUpperCase() || "UNKNOWN";

  if (s === "RECEIVED") {
    return (
      <div
        className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-lg bg-emerald-500/15 border border-emerald-500/30 ${compact ? "text-xs" : "text-sm"}`}
      >
        <span className="text-emerald-400 font-bold">✅ PN ALINDI</span>
        {timestamp && !compact && (
          <span className="text-gray-500 font-mono text-xs">T0 = {timestamp}</span>
        )}
      </div>
    );
  }

  if (s === "INFERRED") {
    return (
      <div
        className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-lg bg-yellow-500/15 border border-yellow-500/30 ${compact ? "text-xs" : "text-sm"}`}
      >
        <span className="text-yellow-400 font-bold">⚡ PN ALINDI</span>
        {!compact && (
          <span className="text-yellow-500/80 text-xs">(downstream sinyallerden çıkarım)</span>
        )}
      </div>
    );
  }

  if (s === "NOT_FOUND" || s === "NOT_RECEIVED") {
    return (
      <div
        className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-lg bg-red-500/15 border border-red-500/30 ${compact ? "text-xs" : "text-sm"}`}
      >
        <span className="text-red-400 font-bold">❌ PN ALINMADI</span>
      </div>
    );
  }

  // UNKNOWN
  return (
    <div
      className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-lg bg-gray-500/15 border border-gray-500/30 ${compact ? "text-xs" : "text-sm"}`}
    >
      <span className="text-gray-400 font-bold">❓ PN BİLİNMİYOR</span>
    </div>
  );
}

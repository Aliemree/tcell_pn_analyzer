"use client";

type PnState =
  | "RECEIVED"
  | "INFERRED"
  | "NOT_FOUND"
  | "NOT_RECEIVED"
  | "OUTGOING"
  | "UNKNOWN"
  | string;

interface PnStatusBadgeProps {
  status: PnState;
  timestamp?: string | null;
  compact?: boolean;
  issue?: string | null;
}

export default function PnStatusBadge({
  status,
  timestamp,
  compact = false,
  issue,
}: PnStatusBadgeProps) {
  const raw = (status ?? "").toString();
  const upper = raw.toUpperCase();
  const isOutgoing = upper === "OUTGOING" || raw === "N/A (Outgoing Call)" || upper.includes("OUTGOING");

  const sizeClass = compact ? "text-xs" : "text-sm";
  const wrapper = `inline-flex items-center gap-2 px-3 py-1.5 rounded-lg ${sizeClass}`;
  const issueText = issue?.trim();

  if (upper === "RECEIVED" || upper === "INFERRED") {
    const color = issueText
      ? "bg-orange-500/15 border border-orange-500/35"
      : "bg-yellow-500/15 border border-yellow-500/30";
    const text = issueText ? "text-orange-300" : "text-yellow-300";
    const label = upper === "INFERRED" ? "PN Inferred" : "PN Received";
    return (
      <div className={`${wrapper} ${color}`}>
        <span className={`${text} font-bold`}>
          {issueText ? `${label} · ${issueText}` : label}
        </span>
        {timestamp && !compact && (
          <span className="text-gray-500 font-mono text-xs">T0 = {timestamp}</span>
        )}
        {!issueText && upper === "INFERRED" && !compact && (
          <span className="text-yellow-500/80 text-xs">(inferred)</span>
        )}
      </div>
    );
  }

  if (isOutgoing) {
    return (
      <div className={`${wrapper} bg-slate-500/15 border border-slate-500/30`}>
        <span className="text-slate-300 font-bold">N/A (outgoing)</span>
        {!compact && (
          <span className="text-slate-400 text-xs">outgoing call — no PN expected</span>
        )}
      </div>
    );
  }

  if (upper === "NOT_FOUND" || upper === "NOT_RECEIVED") {
    return (
      <div className={`${wrapper} bg-red-500/15 border border-red-500/30`}>
        <span className="text-red-400 font-bold">❌ PN Not Received</span>
      </div>
    );
  }

  // UNKNOWN
  return (
    <div className={`${wrapper} bg-gray-500/15 border border-gray-500/30`}>
      <span className="text-gray-400 font-bold">❓ PN Unknown</span>
    </div>
  );
}

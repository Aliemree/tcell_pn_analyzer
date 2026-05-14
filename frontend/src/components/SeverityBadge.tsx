"use client";

type Severity = "critical" | "high" | "medium" | "low" | "info";

interface SeverityBadgeProps {
  severity: Severity | string;
  showLabel?: boolean;
}

const SEVERITY_CONFIG: Record<
  Severity,
  { label: string; color: string; bg: string; border: string; icon: string }
> = {
  critical: {
    label: "KRİTİK",
    color: "text-red-300",
    bg: "bg-red-500/20",
    border: "border-red-500/40",
    icon: "🔴",
  },
  high: {
    label: "YÜKSEK",
    color: "text-orange-300",
    bg: "bg-orange-500/20",
    border: "border-orange-500/40",
    icon: "🟠",
  },
  medium: {
    label: "ORTA",
    color: "text-yellow-300",
    bg: "bg-yellow-500/20",
    border: "border-yellow-500/40",
    icon: "🟡",
  },
  low: {
    label: "DÜŞÜK",
    color: "text-blue-300",
    bg: "bg-blue-500/20",
    border: "border-blue-500/40",
    icon: "🔵",
  },
  info: {
    label: "BİLGİ",
    color: "text-gray-400",
    bg: "bg-gray-500/20",
    border: "border-gray-500/40",
    icon: "⚪",
  },
};

export function classificationToSeverity(classification: string): Severity {
  const cls = classification?.toUpperCase() || "";
  if (cls === "CLIENT_CRASH") return "critical";
  if (
    cls === "PN_FAILURE" ||
    cls === "MEDIA_FAILURE" ||
    cls === "ICE_FAILURE" ||
    cls === "NETWORK_FAILURE" ||
    cls === "NETWORK_ISSUE" ||
    cls === "XMPP_FAILURE"
  )
    return "high";
  if (
    cls === "TOKEN_RACE_CONDITION" ||
    cls === "RACE_CONDITION" ||
    cls === "TIMEOUT_FAILURE" ||
    cls === "DTLS_FAILURE"
  )
    return "medium";
  if (
    cls === "TOKEN_DELAY" ||
    cls === "GSM_CONFLICT" ||
    cls === "USER_NO_ANSWER" ||
    cls === "CALL_MISSED"
  )
    return "low";
  if (cls === "CALL_SUCCESS" || cls === "NORMAL_USER_TERMINATION") return "info";
  return "medium";
}

export default function SeverityBadge({
  severity,
  showLabel = true,
}: SeverityBadgeProps) {
  const key = (severity?.toLowerCase() as Severity) || "info";
  const config = SEVERITY_CONFIG[key] || SEVERITY_CONFIG.info;

  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold border ${config.bg} ${config.border} ${config.color}`}
    >
      <span>{config.icon}</span>
      {showLabel && <span>{config.label}</span>}
    </span>
  );
}

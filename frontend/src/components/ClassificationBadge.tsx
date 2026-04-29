interface ClassificationBadgeProps {
  classification: string;
}

const CONFIG: Record<string, { label: string; color: string; bg: string }> = {
  CALL_SUCCESS: {
    label: "Call Success",
    color: "text-emerald-300",
    bg: "bg-emerald-500/20 border-emerald-500/40",
  },
  NORMAL_USER_TERMINATION: {
    label: "Normal Termination",
    color: "text-emerald-300",
    bg: "bg-emerald-500/20 border-emerald-500/40",
  },
  PN_FAILURE: {
    label: "PN Failure",
    color: "text-red-300",
    bg: "bg-red-500/20 border-red-500/40",
  },
  RACE_CONDITION: {
    label: "Race Condition",
    color: "text-orange-300",
    bg: "bg-orange-500/20 border-orange-500/40",
  },
  NETWORK_FAILURE: {
    label: "Network Failure",
    color: "text-red-300",
    bg: "bg-red-500/20 border-red-500/40",
  },
  GSM_CONFLICT: {
    label: "GSM Conflict",
    color: "text-yellow-300",
    bg: "bg-yellow-500/20 border-yellow-500/40",
  },
  ICE_FAILURE: {
    label: "ICE Failure",
    color: "text-red-300",
    bg: "bg-red-500/20 border-red-500/40",
  },
  TIMEOUT_FAILURE: {
    label: "Timeout",
    color: "text-orange-300",
    bg: "bg-orange-500/20 border-orange-500/40",
  },
  CALL_MISSED: {
    label: "Call Missed",
    color: "text-amber-300",
    bg: "bg-amber-500/20 border-amber-500/40",
  },
  CALL_UNREACHABLE: {
    label: "Unreachable",
    color: "text-rose-300",
    bg: "bg-rose-500/20 border-rose-500/40",
  },
  XMPP_FAILURE: {
    label: "XMPP Failure",
    color: "text-red-300",
    bg: "bg-red-500/20 border-red-500/40",
  },
  DTLS_FAILURE: {
    label: "DTLS Failure",
    color: "text-red-300",
    bg: "bg-red-500/20 border-red-500/40",
  },
  // TXN-specific classifications
  SUCCESS: {
    label: "Success",
    color: "text-emerald-300",
    bg: "bg-emerald-500/20 border-emerald-500/40",
  },
  USER_NO_ANSWER: {
    label: "User No Answer",
    color: "text-amber-300",
    bg: "bg-amber-500/20 border-amber-500/40",
  },
  TOKEN_RACE_CONDITION: {
    label: "Token Race Condition",
    color: "text-orange-300",
    bg: "bg-orange-500/20 border-orange-500/40",
  },
  NETWORK_ISSUE: {
    label: "Network Issue",
    color: "text-red-300",
    bg: "bg-red-500/20 border-red-500/40",
  },
  MEDIA_FAILURE: {
    label: "Media Failure",
    color: "text-red-300",
    bg: "bg-red-500/20 border-red-500/40",
  },
  CLIENT_CRASH: {
    label: "Client Crash",
    color: "text-rose-300",
    bg: "bg-rose-500/20 border-rose-500/40",
  },
  TOKEN_DELAY: {
    label: "Token Delay",
    color: "text-yellow-300",
    bg: "bg-yellow-500/20 border-yellow-500/40",
  },
  UNKNOWN_FAILURE: {
    label: "Unknown",
    color: "text-gray-300",
    bg: "bg-gray-500/20 border-gray-500/40",
  },
};

export default function ClassificationBadge({
  classification,
}: ClassificationBadgeProps) {
  const cfg = CONFIG[classification] ?? {
    label: classification,
    color: "text-gray-300",
    bg: "bg-gray-500/20 border-gray-500/40",
  };

  return (
    <span
      className={`inline-flex items-center px-3 py-1.5 rounded-lg text-sm font-semibold border ${cfg.bg} ${cfg.color}`}
    >
      {cfg.label}
    </span>
  );
}

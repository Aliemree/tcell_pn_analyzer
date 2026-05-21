/**
 * Single source of truth for classification labels, colors, and severity.
 *
 * The backend emits any of the strings in `ClassificationKey`. Every place
 * in the UI that displays a classification (badge, history table, dashboard
 * bar chart, analysis detail) should import from this module so the same
 * enum always renders with the same label and palette.
 */

export type ClassificationKey =
  | "CALL_SUCCESS"
  | "NORMAL_USER_TERMINATION"
  | "SUCCESS"
  | "PN_FAILURE"
  | "RACE_CONDITION"
  | "TOKEN_RACE_CONDITION"
  | "TOKEN_DELAY"
  | "NETWORK_FAILURE"
  | "NETWORK_ISSUE"
  | "XMPP_FAILURE"
  | "GSM_CONFLICT"
  | "ICE_FAILURE"
  | "MEDIA_FAILURE"
  | "DTLS_FAILURE"
  | "TIMEOUT_FAILURE"
  | "CLIENT_CRASH"
  | "CALL_MISSED"
  | "CALL_MISSED_CLASSIFICATION"
  | "USER_NO_ANSWER"
  | "CALL_UNREACHABLE"
  | "CALL_UNREACHABLE_CLASSIFICATION"
  | "CALLEE_BUSY"
  | "CALLEE_DECLINE"
  | "CALLER_CANCEL"
  | "AUTH_FAILURE"
  | "OFFER_FAILURE"
  | "OFFER_TIMEOUT"
  | "UNKNOWN_FAILURE";

export interface ClassificationStyle {
  label: string;
  /** Tailwind text color (used on dark backgrounds) */
  text: string;
  /** Tailwind background + border classes */
  bg: string;
  /** Solid hue used for charts and small dots */
  solid: string;
  severity: "success" | "warning" | "error" | "neutral";
}

const STYLES: Record<string, ClassificationStyle> = {
  CALL_SUCCESS: {
    label: "PN Received",
    text: "text-yellow-300",
    bg: "bg-yellow-500/20 border border-yellow-500/40",
    solid: "bg-yellow-500",
    severity: "warning",
  },
  NORMAL_USER_TERMINATION: {
    label: "PN Received",
    text: "text-yellow-300",
    bg: "bg-yellow-500/20 border border-yellow-500/40",
    solid: "bg-yellow-500",
    severity: "warning",
  },
  SUCCESS: {
    label: "PN Received",
    text: "text-yellow-300",
    bg: "bg-yellow-500/20 border border-yellow-500/40",
    solid: "bg-yellow-500",
    severity: "warning",
  },
  PN_FAILURE: {
    label: "PN Failure",
    text: "text-red-300",
    bg: "bg-red-500/20 border border-red-500/40",
    solid: "bg-red-500",
    severity: "error",
  },
  RACE_CONDITION: {
    label: "Race Condition",
    text: "text-orange-300",
    bg: "bg-orange-500/20 border border-orange-500/40",
    solid: "bg-orange-500",
    severity: "warning",
  },
  TOKEN_RACE_CONDITION: {
    label: "Token Race Condition",
    text: "text-orange-300",
    bg: "bg-orange-500/20 border border-orange-500/40",
    solid: "bg-orange-500",
    severity: "warning",
  },
  TOKEN_DELAY: {
    label: "Token Delay",
    text: "text-yellow-300",
    bg: "bg-yellow-500/20 border border-yellow-500/40",
    solid: "bg-yellow-500",
    severity: "warning",
  },
  NETWORK_FAILURE: {
    label: "Network Failure",
    text: "text-red-300",
    bg: "bg-red-500/20 border border-red-500/40",
    solid: "bg-red-500",
    severity: "error",
  },
  NETWORK_ISSUE: {
    label: "Network Issue",
    text: "text-red-300",
    bg: "bg-red-500/20 border border-red-500/40",
    solid: "bg-red-500",
    severity: "error",
  },
  XMPP_FAILURE: {
    label: "XMPP Failure",
    text: "text-red-300",
    bg: "bg-red-500/20 border border-red-500/40",
    solid: "bg-red-500",
    severity: "error",
  },
  GSM_CONFLICT: {
    label: "GSM Conflict",
    text: "text-yellow-300",
    bg: "bg-yellow-500/20 border border-yellow-500/40",
    solid: "bg-yellow-500",
    severity: "warning",
  },
  ICE_FAILURE: {
    label: "ICE Failure",
    text: "text-red-300",
    bg: "bg-red-500/20 border border-red-500/40",
    solid: "bg-red-500",
    severity: "error",
  },
  MEDIA_FAILURE: {
    label: "Media Failure",
    text: "text-red-300",
    bg: "bg-red-500/20 border border-red-500/40",
    solid: "bg-red-500",
    severity: "error",
  },
  DTLS_FAILURE: {
    label: "DTLS Failure",
    text: "text-red-300",
    bg: "bg-red-500/20 border border-red-500/40",
    solid: "bg-red-500",
    severity: "error",
  },
  TIMEOUT_FAILURE: {
    label: "Timeout",
    text: "text-orange-300",
    bg: "bg-orange-500/20 border border-orange-500/40",
    solid: "bg-orange-500",
    severity: "error",
  },
  CLIENT_CRASH: {
    label: "Client Crash",
    text: "text-rose-300",
    bg: "bg-rose-500/20 border border-rose-500/40",
    solid: "bg-rose-500",
    severity: "error",
  },
  CALL_MISSED: {
    label: "Call Missed",
    text: "text-amber-300",
    bg: "bg-amber-500/20 border border-amber-500/40",
    solid: "bg-amber-500",
    severity: "warning",
  },
  CALL_MISSED_CLASSIFICATION: {
    label: "Missed",
    text: "text-amber-300",
    bg: "bg-amber-500/20 border border-amber-500/40",
    solid: "bg-amber-500",
    severity: "warning",
  },
  USER_NO_ANSWER: {
    label: "No Answer",
    text: "text-amber-300",
    bg: "bg-amber-500/20 border border-amber-500/40",
    solid: "bg-amber-500",
    severity: "warning",
  },
  CALL_UNREACHABLE: {
    label: "Unreachable",
    text: "text-rose-300",
    bg: "bg-rose-500/20 border border-rose-500/40",
    solid: "bg-rose-500",
    severity: "error",
  },
  CALL_UNREACHABLE_CLASSIFICATION: {
    label: "Unreachable",
    text: "text-rose-300",
    bg: "bg-rose-500/20 border border-rose-500/40",
    solid: "bg-rose-500",
    severity: "error",
  },
  CALLEE_BUSY: {
    label: "Callee Busy",
    text: "text-amber-300",
    bg: "bg-amber-500/20 border border-amber-500/40",
    solid: "bg-amber-500",
    severity: "warning",
  },
  CALLEE_DECLINE: {
    label: "Declined",
    text: "text-rose-300",
    bg: "bg-rose-500/20 border border-rose-500/40",
    solid: "bg-rose-500",
    severity: "warning",
  },
  CALLER_CANCEL: {
    label: "Caller Cancelled",
    text: "text-orange-300",
    bg: "bg-orange-500/20 border border-orange-500/40",
    solid: "bg-orange-500",
    severity: "warning",
  },
  AUTH_FAILURE: {
    label: "Auth Failure",
    text: "text-red-300",
    bg: "bg-red-500/20 border border-red-500/40",
    solid: "bg-red-500",
    severity: "error",
  },
  OFFER_FAILURE: {
    label: "Offer Failure",
    text: "text-red-300",
    bg: "bg-red-500/20 border border-red-500/40",
    solid: "bg-red-500",
    severity: "error",
  },
  OFFER_TIMEOUT: {
    label: "Offer Timeout",
    text: "text-orange-300",
    bg: "bg-orange-500/20 border border-orange-500/40",
    solid: "bg-orange-500",
    severity: "warning",
  },
  UNKNOWN_FAILURE: {
    label: "Unknown",
    text: "text-gray-300",
    bg: "bg-gray-500/20 border border-gray-500/40",
    solid: "bg-gray-500",
    severity: "neutral",
  },
};

const DEFAULT_STYLE: ClassificationStyle = {
  label: "Unknown",
  text: "text-gray-300",
  bg: "bg-gray-500/20 border border-gray-500/40",
  solid: "bg-gray-500",
  severity: "neutral",
};

export function getClassificationStyle(value: string | null | undefined): ClassificationStyle {
  if (!value) return DEFAULT_STYLE;
  return STYLES[value] ?? { ...DEFAULT_STYLE, label: value };
}

export function classificationLabel(value: string | null | undefined): string {
  return getClassificationStyle(value).label;
}

import { classificationLabel } from "./classifications";

type PnIssueInput = {
  classification?: string | null;
  token_status?: string | null;
  xmpp_status?: string | null;
  ice_status?: string | null;
  secondary_issues?: string[] | null;
};

const CLEAN_CLASSIFICATIONS = new Set([
  "CALL_SUCCESS",
  "NORMAL_USER_TERMINATION",
  "SUCCESS",
]);

function normalize(value: string | null | undefined): string {
  return (value || "").toUpperCase();
}

function compactIssue(value: string): string {
  const cleaned = value.replace(/_/g, " ").trim();
  return cleaned.length > 34 ? `${cleaned.slice(0, 31)}...` : cleaned;
}

function statusIssue(label: string, value: string | null | undefined): string | null {
  const upper = normalize(value);
  if (!upper) return null;
  if (/MISSING|FAILED|FAILURE|TIMEOUT|ERROR|CRASH|UNREACHABLE|NOT_RECEIVED|NOT_FOUND|DELAY/.test(upper)) {
    return `${label}: ${compactIssue(value || "")}`;
  }
  return null;
}

export function isPnReceived(status: string | null | undefined): boolean {
  const upper = normalize(status);
  return upper === "RECEIVED" || upper === "INFERRED";
}

export function isPnNotReceived(status: string | null | undefined): boolean {
  const upper = normalize(status);
  return upper === "NOT_RECEIVED" || upper === "NOT_FOUND";
}

export function getPnIssueLabel(result: PnIssueInput | null | undefined): string | null {
  if (!result) return null;

  const classification = normalize(result.classification);
  if (classification && !CLEAN_CLASSIFICATIONS.has(classification)) {
    return compactIssue(classificationLabel(result.classification));
  }

  const issue =
    statusIssue("Token", result.token_status) ||
    statusIssue("XMPP", result.xmpp_status) ||
    statusIssue("ICE", result.ice_status);
  if (issue) return issue;

  const firstSecondary = result.secondary_issues?.find(Boolean);
  return firstSecondary ? compactIssue(firstSecondary) : null;
}

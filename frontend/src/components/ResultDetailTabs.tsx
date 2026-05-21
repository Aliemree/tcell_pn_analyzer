"use client";

import { useState } from "react";
import { AnalysisResult, getReport } from "@/lib/api";
import PnStatusBadge from "./PnStatusBadge";
import CallTimeline from "./CallTimeline";
import { getPnIssueLabel } from "@/lib/pn";

interface Props {
  result: AnalysisResult;
  historyId?: number | null;
}

type Tab = "overview" | "timeline" | "technical" | "actions";

const TABS: { key: Tab; label: string; icon: string }[] = [
  { key: "overview", label: "Overview", icon: "📋" },
  { key: "timeline", label: "Timeline", icon: "⏱" },
  { key: "technical", label: "Technical", icon: "⚙️" },
  { key: "actions", label: "Actions & Report", icon: "🎯" },
];

export default function ResultDetailTabs({ result, historyId }: Props) {
  const [activeTab, setActiveTab] = useState<Tab>("overview");
  const [reportContent, setReportContent] = useState<string>("");
  const [reportLoading, setReportLoading] = useState(false);

  const loadReport = async (type: "executive" | "technical") => {
    if (!historyId) return;
    setReportLoading(true);
    try {
      const data = await getReport(historyId, type);
      setReportContent(data.content || "Report not found.");
    } catch {
      setReportContent("Failed to load report.");
    }
    setReportLoading(false);
  };

  // Build the info cards list — only render cards with non-empty values
  // so we don't show "null" / "Unknown" filler rows.
  const infoCards: { label: string; value: React.ReactNode; tone: string }[] = [];
  if (result.caller_msisdn) {
    infoCards.push({
      label: "Log Owner (B Client)",
      value: <span className="text-sm font-mono font-bold text-blue-300" title={result.caller_msisdn}>{result.caller_msisdn}</span>,
      tone: "bg-blue-500/5 border-blue-500/20",
    });
  }
  if (result.callee_msisdn) {
    infoCards.push({
      label: "Remote Party (A Client)",
      value: <span className="text-sm font-mono font-bold text-purple-300" title={result.callee_msisdn}>{result.callee_msisdn}</span>,
      tone: "bg-purple-500/5 border-purple-500/20",
    });
  }
  if (result.call_direction) {
    infoCards.push({
      label: "Direction",
      value: (
        <span className={`text-sm font-bold ${result.call_direction === "outgoing" ? "text-green-400" : "text-orange-400"}`}>
          {result.call_direction === "outgoing" ? "📤 Outgoing" : "📥 Incoming"}
        </span>
      ),
      tone: "bg-emerald-500/5 border-emerald-500/20",
    });
  }
  if (result.call_start_time) {
    infoCards.push({
      label: "Call Start",
      value: <span className="text-xs font-mono text-cyan-300">{result.call_start_time}</span>,
      tone: "bg-cyan-500/5 border-cyan-500/20",
    });
  }
  if (result.answer_time) {
    infoCards.push({
      label: "Answer Time",
      value: <span className="text-xs font-mono text-emerald-300">{result.answer_time}</span>,
      tone: "bg-emerald-500/5 border-emerald-500/20",
    });
  }
  if (result.call_end_reason) {
    infoCards.push({
      label: "End Reason",
      value: (
        <span className="text-sm font-bold text-orange-300">
          {result.call_end_reason}
          {result.call_end_subreason ? ` (${result.call_end_subreason})` : ""}
        </span>
      ),
      tone: "bg-orange-500/5 border-orange-500/20",
    });
  }
  if (result.os_type) {
    infoCards.push({
      label: "OS",
      value: <span className="text-sm font-bold text-indigo-300">{result.os_type}{result.os_version ? ` ${result.os_version}` : ""}</span>,
      tone: "bg-indigo-500/5 border-indigo-500/20",
    });
  }
  if (result.call_resume_count != null && result.call_resume_count > 0) {
    infoCards.push({
      label: "App Re-activated",
      value: <span className="text-sm font-bold text-red-300">🔄 {result.call_resume_count}×</span>,
      tone: "bg-red-500/5 border-red-500/20",
    });
  }
  if (result.room_name) {
    infoCards.push({
      label: "Room",
      value: <span className="text-xs font-mono text-gray-300 break-all" title={result.room_name}>{result.room_name}</span>,
      tone: "bg-gray-500/5 border-gray-600/30",
    });
  }

  return (
    <div className="space-y-4">
      {/* Headline row: PN + platform + event count */}
      <div className="flex flex-wrap items-center gap-3 bg-[var(--bg-secondary)] rounded-xl border border-gray-700 p-4">
        <PnStatusBadge status={result.pn_status || "UNKNOWN"} issue={getPnIssueLabel(result)} compact />
        <div className="text-xs text-gray-400 ml-auto flex gap-4">
          <span><span className="text-gray-500">Platform</span> <span className="text-gray-200 font-medium">{result.platform || "—"}</span></span>
          <span><span className="text-gray-500">Events</span> <span className="text-blue-400 font-semibold">{result.event_count}</span></span>
        </div>
      </div>

      {/* Compact info cards — only those with real values */}
      {infoCards.length > 0 && (
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
          {infoCards.map((card, i) => (
            <div key={i} className={`border rounded-lg p-3 ${card.tone}`}>
              <div className="text-[10px] uppercase tracking-wider text-gray-400 mb-1">{card.label}</div>
              {card.value}
            </div>
          ))}
        </div>
      )}

      {/* Tab Navigation — 4 grouped tabs */}
      <div className="flex gap-1 border-b border-gray-700 overflow-x-auto pb-0">
        {TABS.map((tab) => (
          <button
            key={tab.key}
            onClick={() => setActiveTab(tab.key)}
            className={`flex items-center gap-1.5 px-4 py-2.5 text-sm font-medium whitespace-nowrap border-b-2 transition-colors ${
              activeTab === tab.key
                ? "border-blue-400 text-blue-400 bg-blue-500/10"
                : "border-transparent text-gray-400 hover:text-gray-200 hover:bg-white/5"
            }`}
          >
            <span>{tab.icon}</span>
            <span>{tab.label}</span>
          </button>
        ))}
      </div>

      {/* Tab Content */}
      <div className="min-h-[300px]">
        {activeTab === "overview" && <OverviewTab result={result} />}
        {activeTab === "timeline" && <TimelineTab result={result} />}
        {activeTab === "technical" && <TechnicalTab result={result} />}
        {activeTab === "actions" && (
          <ActionsReportTab
            result={result}
            historyId={historyId}
            content={reportContent}
            loading={reportLoading}
            onLoad={loadReport}
          />
        )}
      </div>
    </div>
  );
}

// ── Tab: Overview (was Summary + Root Cause) ──────────────
function OverviewTab({ result }: { result: AnalysisResult }) {
  const cls = (result.classification || "").replace(/_/g, " ").toLowerCase();
  return (
    <div className="space-y-4">
      <div className="bg-[var(--bg-secondary)] rounded-xl border border-gray-700 p-6 space-y-4">
        <div>
          <h3 className="text-xs uppercase tracking-wider text-gray-500 mb-1">Root cause</h3>
          <p className="text-gray-200 text-lg">{result.root_cause || `Call classified as "${cls}".`}</p>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <h3 className="text-xs uppercase tracking-wider text-gray-500 mb-1">User experience</h3>
            <p className="text-gray-300">{getUserExperience(result.classification)}</p>
          </div>
          <div>
            <h3 className="text-xs uppercase tracking-wider text-gray-500 mb-1">Failure layer</h3>
            <p className="text-gray-300">{getIssueLocation(result)}</p>
          </div>
        </div>
      </div>

      {result.secondary_issues && result.secondary_issues.length > 0 && (
        <div className="bg-[var(--bg-secondary)] rounded-xl border border-gray-700 p-6">
          <h3 className="text-sm font-semibold text-gray-300 mb-3">Secondary issues</h3>
          <ul className="space-y-2">
            {result.secondary_issues.map((issue, i) => (
              <li key={i} className="flex items-start gap-2 text-sm text-yellow-300">
                <span className="mt-0.5">⚠️</span>
                <span>{issue}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {result.explanation && (
        <div className="bg-[var(--bg-secondary)] rounded-xl border border-gray-700 p-6">
          <h3 className="text-xs uppercase tracking-wider text-gray-500 mb-2">Detailed explanation</h3>
          <p className="text-gray-300 text-sm leading-relaxed">{result.explanation}</p>
        </div>
      )}
    </div>
  );
}

function TimelineTab({ result }: { result: AnalysisResult }) {
  if (!result.timeline || result.timeline.length === 0) {
    return <div className="text-gray-500 text-center py-10">No timeline data available.</div>;
  }
  return <CallTimeline timeline={result.timeline} />;
}

function TechnicalTab({ result }: { result: AnalysisResult }) {
  return (
    <div className="space-y-4">
      <div className="bg-[var(--bg-secondary)] rounded-xl border border-gray-700 p-6">
        <h3 className="text-sm font-semibold text-gray-300 mb-4">VoIP pipeline states</h3>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <StateCell label="PN" value={result.pn_status} />
          <StateCell label="Token" value={result.token_status} />
          <StateCell label="XMPP" value={result.xmpp_status} />
          <StateCell label="ICE" value={result.ice_status} />
        </div>
      </div>

      <div className="bg-[var(--bg-secondary)] rounded-xl border border-gray-700 p-6">
        <h3 className="text-sm font-semibold text-gray-300 mb-3">Identifiers</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-2 text-sm">
          {result.call_id && <IdRow label="Call ID" value={result.call_id} />}
          {result.room_name && <IdRow label="Room Name" value={result.room_name} />}
          {result.platform && <IdRow label="Platform" value={result.platform} />}
          <IdRow label="Event Count" value={String(result.event_count)} />
          {result.call_start_time && <IdRow label="Call Start" value={result.call_start_time} />}
          {result.answer_time && <IdRow label="Answer Time" value={result.answer_time} />}
          {result.call_end_reason && <IdRow label="End Reason" value={`${result.call_end_reason}${result.call_end_subreason ? ` / ${result.call_end_subreason}` : ""}`} />}
          {result.call_direction && <IdRow label="Direction" value={result.call_direction} />}
          {result.os_type && <IdRow label="OS" value={`${result.os_type}${result.os_version ? " " + result.os_version : ""}`} />}
          {result.call_number != null && <IdRow label="Call #" value={String(result.call_number)} />}
        </div>
      </div>
    </div>
  );
}

function ActionsReportTab({
  result,
  historyId,
  content,
  loading,
  onLoad,
}: {
  result: AnalysisResult;
  historyId?: number | null;
  content: string;
  loading: boolean;
  onLoad: (type: "executive" | "technical") => void;
}) {
  const actions = getActionsForClassification(result.classification);

  const downloadMd = (text: string, filename: string) => {
    const blob = new Blob([text], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div className="space-y-3">
        <h3 className="text-sm font-semibold text-gray-300">Recommended actions</h3>
        {actions.map((action, i) => (
          <div key={i} className="bg-[var(--bg-secondary)] rounded-xl border border-gray-700 p-5">
            <div className="flex items-center gap-3 mb-2">
              <span className={`px-2 py-0.5 rounded text-xs font-bold ${
                action.priority === "critical" ? "bg-red-500/20 text-red-400" :
                action.priority === "high" ? "bg-orange-500/20 text-orange-400" :
                "bg-blue-500/20 text-blue-400"
              }`}>
                {action.priority.toUpperCase()}
              </span>
              <span className="px-2 py-0.5 rounded text-xs bg-gray-700 text-gray-300">
                {action.who}
              </span>
            </div>
            <h4 className="text-gray-200 font-semibold mb-1">{action.title}</h4>
            <p className="text-gray-400 text-sm mb-2">{action.explanation}</p>
            <div className="text-sm text-blue-300 bg-blue-500/5 border border-blue-500/20 rounded-lg p-3">
              <span className="font-medium">Next step:</span> {action.step}
            </div>
          </div>
        ))}
      </div>

      <div className="border-t border-gray-700 pt-4">
        <h3 className="text-sm font-semibold text-gray-300 mb-3">Generate report</h3>
        <div className="flex flex-wrap gap-3">
          <button
            onClick={() => onLoad("executive")}
            disabled={!historyId}
            className="px-4 py-2 bg-blue-600 hover:bg-blue-500 disabled:bg-gray-700 disabled:text-gray-500 text-white rounded-lg text-sm font-medium transition-colors"
          >
            📋 Executive Summary
          </button>
          <button
            onClick={() => onLoad("technical")}
            disabled={!historyId}
            className="px-4 py-2 bg-purple-600 hover:bg-purple-500 disabled:bg-gray-700 disabled:text-gray-500 text-white rounded-lg text-sm font-medium transition-colors"
          >
            ⚙️ Technical Report
          </button>
          {content && (
            <button
              onClick={() => downloadMd(content, `report_${historyId}.md`)}
              className="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg text-sm font-medium transition-colors"
            >
              ⬇️ Download (.md)
            </button>
          )}
        </div>
        {!historyId && (
          <p className="text-gray-500 text-sm mt-2">A report can only be generated after the analysis has been persisted.</p>
        )}
        {loading && <div className="text-gray-400 animate-pulse mt-3">Generating report…</div>}
        {content && !loading && (
          <div className="mt-3 bg-[var(--bg-secondary)] rounded-xl border border-gray-700 p-6">
            <pre className="whitespace-pre-wrap text-sm text-gray-300 font-mono leading-relaxed">{content}</pre>
          </div>
        )}
      </div>
    </div>
  );
}

// ── Helpers ───────────────────────────────────────────────
function StateCell({ label, value }: { label: string; value?: string | null }) {
  // Render an explicit "—" placeholder for missing data rather than the
  // misleading "Unknown" gray pill — it makes clear no information was found.
  const v = value && value !== "Unknown" ? value : "—";
  const isUnknown = v === "—";
  const isGood = !isUnknown && /CONNECTED|READY|RECEIVED|ESTABLISHED|SUCCESS|NORMAL|STABLE/i.test(v);
  const isBad = !isUnknown && /FAILED|MISSING|NOT_FOUND|ERROR|TIMEOUT|CRASH|ABORT|BLOCKED|UNREACHABLE/i.test(v);
  const isWarn = !isUnknown && /BUSY|CANCEL|DECLINE|NO_ANSWER|GSM|HOLD|LONG_CALL|DELAYED/i.test(v);
  const color = isGood ? "text-emerald-400 border-emerald-500/30 bg-emerald-500/10"
    : isBad ? "text-red-400 border-red-500/30 bg-red-500/10"
    : isWarn ? "text-amber-400 border-amber-500/30 bg-amber-500/10"
    : "text-gray-400 border-gray-600 bg-gray-500/10";

  return (
    <div className={`rounded-lg border p-3 text-center ${color}`}>
      <div className="text-[10px] uppercase tracking-wider opacity-70">{label}</div>
      <div className="text-xs font-bold mt-1 truncate">{v}</div>
    </div>
  );
}

function IdRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center gap-2">
      <span className="text-gray-500 min-w-[100px]">{label}:</span>
      <span className="font-mono text-blue-400 text-xs truncate">{value}</span>
    </div>
  );
}

function getUserExperience(cls: string): string {
  const map: Record<string, string> = {
    PN_FAILURE: "The user never received the incoming-call notification.",
    RACE_CONDITION: "The notification arrived but the app could not get ready in time.",
    TOKEN_DELAY: "Call setup was delayed and the user waited longer than expected.",
    XMPP_FAILURE: "Call signaling could not be delivered.",
    ICE_FAILURE: "The voice connection could not be established.",
    MEDIA_FAILURE: "The connection was established but media did not flow.",
    NETWORK_FAILURE: "A network problem dropped the call.",
    CLIENT_CRASH: "The app crashed and the call was cut.",
    GSM_CONFLICT: "A GSM call interrupted the VoIP call.",
    CALL_SUCCESS: "The call completed successfully.",
    NORMAL_USER_TERMINATION: "The call ended normally after the user hung up.",
    CALL_MISSED: "The call was not answered.",
    CALL_MISSED_CLASSIFICATION: "The call was not answered.",
    CALLEE_BUSY: "The remote party was busy and the call could not connect.",
    CALLER_CANCEL: "The caller cancelled the call before it was answered.",
    CALLEE_DECLINE: "The remote party declined the call.",
    AUTH_FAILURE: "Authentication failed, preventing call setup.",
    CALL_UNREACHABLE: "The remote party could not be reached.",
    CALL_UNREACHABLE_CLASSIFICATION: "The remote party could not be reached.",
  };
  return map[cls] || "The call did not complete.";
}

function getIssueLocation(result: AnalysisResult): string {
  const cls = result.classification || "";
  if (cls.includes("PN")) return "📡 Push Notification layer";
  if (cls.includes("TOKEN") || cls.includes("RACE")) return "🔑 Token / Auth layer";
  if (cls.includes("XMPP")) return "📨 XMPP signaling layer";
  if (cls.includes("ICE") || cls.includes("MEDIA")) return "🔊 Media / WebRTC layer";
  if (cls.includes("NETWORK")) return "🌐 Network layer";
  if (cls.includes("CRASH")) return "💥 Client application";
  if (cls.includes("SUCCESS")) return "✅ No issue";
  if (cls.includes("BUSY")) return "📞 Remote party busy";
  if (cls.includes("CANCEL")) return "↩️ Caller cancelled";
  if (cls.includes("DECLINE")) return "❌ Remote party declined";
  if (cls.includes("AUTH")) return "🔑 Authentication layer";
  if (cls.includes("UNREACHABLE")) return "📡 Reachability layer";
  if (cls.includes("MISSED")) return "📞 Missed call";
  return "❓ Could not determine";
}

interface ActionTemplate {
  title: string;
  who: string;
  priority: string;
  explanation: string;
  step: string;
}

function getActionsForClassification(cls: string): ActionTemplate[] {
  const templates: Record<string, ActionTemplate[]> = {
    PN_FAILURE: [
      { title: "FCM/APNs token check", who: "Backend Dev", priority: "critical", explanation: "The push notification did not reach the device.", step: "Verify push token validity and review delivery logs." },
      { title: "Device connectivity", who: "Mobile Dev", priority: "high", explanation: "The device's network state needs to be inspected.", step: "Inspect Wi-Fi / LTE state and battery saver settings." },
    ],
    RACE_CONDITION: [
      { title: "Token synchronization", who: "Mobile Dev", priority: "critical", explanation: "The token was not ready when PN arrived.", step: "Review VoipPnFetcher timing and the fallback mechanism." },
    ],
    XMPP_FAILURE: [
      { title: "XMPP server health", who: "Backend Dev", priority: "critical", explanation: "XMPP connection could not be established.", step: "Check XMPP server uptime and TLS certificate." },
    ],
    ICE_FAILURE: [
      { title: "TURN/STUN reachability", who: "Backend Dev", priority: "critical", explanation: "ICE connection failed.", step: "Verify TURN server access and the client's NAT type." },
    ],
    CALL_SUCCESS: [
      { title: "No issue detected", who: "Support", priority: "low", explanation: "Call completed successfully.", step: "Inform the user that the call completed normally." },
    ],
    CALLEE_BUSY: [
      { title: "Busy state", who: "Support", priority: "medium", explanation: "The remote party was on another call.", step: "Inform the user and suggest retrying later." },
    ],
    CALLER_CANCEL: [
      { title: "Caller cancelled", who: "Support", priority: "low", explanation: "Caller cancelled before answer.", step: "User behaviour — no action required." },
    ],
    CALLEE_DECLINE: [
      { title: "Call declined", who: "Support", priority: "low", explanation: "Remote party actively declined the call.", step: "User behaviour — no action required." },
    ],
    AUTH_FAILURE: [
      { title: "Token refresh check", who: "Backend Dev", priority: "critical", explanation: "Authentication failed.", step: "Check auth token validity and the refresh mechanism." },
    ],
    CALL_MISSED: [
      { title: "Missed call follow-up", who: "Support", priority: "medium", explanation: "Call was not answered.", step: "Verify push notification delivery state." },
    ],
    CALL_MISSED_CLASSIFICATION: [
      { title: "Missed call follow-up", who: "Support", priority: "medium", explanation: "Call was not answered.", step: "Verify push notification delivery state." },
    ],
    NORMAL_USER_TERMINATION: [
      { title: "Normal termination", who: "Support", priority: "low", explanation: "Call ended by the user.", step: "No action — call completed normally." },
    ],
    TIMEOUT_FAILURE: [
      { title: "Timeout analysis", who: "Mobile Dev", priority: "high", explanation: "Call setup timed out.", step: "Inspect ICE/DTLS handshake durations and XMPP signaling." },
    ],
    GSM_CONFLICT: [
      { title: "GSM conflict", who: "Support", priority: "medium", explanation: "A GSM call interrupted the VoIP call.", step: "Inform the user about the GSM interruption." },
    ],
    NETWORK_FAILURE: [
      { title: "Network issue", who: "Network Ops", priority: "high", explanation: "Network connectivity problem detected.", step: "Inspect the user's network connection and signal quality." },
    ],
    DTLS_FAILURE: [
      { title: "DTLS handshake failure", who: "Backend Dev", priority: "critical", explanation: "Secure media channel could not be established.", step: "Inspect DTLS certificate and handshake parameters." },
    ],
    CALL_UNREACHABLE: [
      { title: "Unreachable user", who: "Support", priority: "medium", explanation: "Remote party offline or unreachable.", step: "Verify push delivery and device reachability." },
    ],
    CALL_UNREACHABLE_CLASSIFICATION: [
      { title: "Unreachable user", who: "Support", priority: "medium", explanation: "Remote party offline or unreachable.", step: "Verify push delivery and device reachability." },
    ],
  };
  return templates[cls] || [
    { title: "Manual investigation", who: "Mobile Dev", priority: "medium", explanation: "Automatic analysis was inconclusive.", step: "Inspect the raw log file manually." },
  ];
}

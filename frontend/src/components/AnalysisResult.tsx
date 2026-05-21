"use client";

import { AnalysisResult } from "@/lib/api";
import PnStatusBadge from "./PnStatusBadge";
import CallTimeline from "./CallTimeline";
import { getPnIssueLabel } from "@/lib/pn";

// Only show PN-flow relevant events in the timeline
const PN_EVENT_TYPES = new Set([
  "PN_RECEIVED", "VOIP_PN", "VOIP_PN_IOS", "MISSED_CALL_PN", "PN_DISPLAYED",
  "CALLKIT_INCOMING", "APP_WAKE", "APP_LAUNCH",
  "TOKEN_MISSING", "TOKEN_READY",
  "CALL_INITIATE", "CALL_INCOMING",
  "RINGING",
  "ROOM_JOINED", "CONFERENCE_JOINED", "CONFERENCE_WILL_JOIN",
  "NSE_PN_RECEIVED", "NSE_COMPLETED", "NSE_XMPP_CONNECTED",
]);

// Semantic color system (same logic as page.tsx)
type ClsColors = { text: string; bg: string; border: string };
function clsColors(cls: string | null): ClsColors {
  const c = (cls || "").toUpperCase();
  if (c === "CALL_SUCCESS" || c === "SUCCESS")
    return { text: "text-emerald-400", bg: "bg-emerald-500/10", border: "border-emerald-500/20" };
  if (c.includes("MISSED") || c.includes("UNREACHABLE"))
    return { text: "text-slate-400", bg: "bg-slate-500/10", border: "border-slate-600" };
  if (c.includes("TOKEN_DELAY") || c.includes("TIMEOUT") || c.includes("GSM"))
    return { text: "text-amber-400", bg: "bg-amber-500/10", border: "border-amber-500/20" };
  return { text: "text-red-400", bg: "bg-red-500/10", border: "border-red-500/20" };
}

function clsLabel(cls: string | null): string {
  return (cls || "UNKNOWN").replace(/_CLASSIFICATION$/, "").replace(/_/g, " ");
}

interface AnalysisResultCardProps {
  result: AnalysisResult;
  index: number;
  detailMode?: boolean;
}

export default function AnalysisResultCard({
  result,
  index,
  detailMode = false,
}: AnalysisResultCardProps) {
  const { text: clsText, bg: clsBg, border: clsBorder } = clsColors(result.classification);

  const content = (
    <div className="space-y-5">

      {/* ── Hero: classification ── */}
      <div className={`rounded-lg border p-4 ${clsBg} ${clsBorder}`}>
        <div className={`text-xl font-bold tracking-tight ${clsText}`}>
          {clsLabel(result.classification)}
        </div>
        <div className="flex flex-wrap gap-4 mt-2 text-xs text-gray-500">
          {result.call_id && (
            <span className="font-mono break-all" title={result.call_id}>
              {result.call_id}
            </span>
          )}
          {result.room_name && (
            <span className="font-mono break-all" title={result.room_name}>
              {result.room_name}
            </span>
          )}
          {result.call_direction && (
            <span className={result.call_direction === "incoming" ? "text-cyan-400" : "text-orange-400"}>
              {result.call_direction === "incoming" ? "📥 Incoming" : "📤 Outgoing"}
            </span>
          )}
          <span>📱 {result.platform} · {result.event_count} events</span>
        </div>
      </div>

      {/* ── PN Status ── */}
      <div>
        <PnStatusBadge
          status={result.pn_status || "UNKNOWN"}
          issue={getPnIssueLabel(result)}
        />
      </div>

      {/* ── Root Cause ── */}
      <div className="bg-[var(--bg-card)] rounded-lg border border-gray-700/60 p-4">
        <div className="text-[10px] font-semibold text-gray-500 uppercase tracking-wider mb-2">Root Cause</div>
        <p className="text-gray-200 text-sm leading-relaxed break-words">{result.root_cause}</p>
      </div>

      {/* ── Status Grid ── */}
      <div className="grid grid-cols-4 gap-2">
        <StatusCell label="PN" value={result.pn_status} />
        <StatusCell label="Token" value={result.token_status} />
        <StatusCell label="XMPP" value={result.xmpp_status} />
        <StatusCell label="ICE" value={result.ice_status} />
      </div>

      {/* ── Client A / B ── */}
      {(result.caller_msisdn || result.callee_msisdn) && (
        <div className="bg-[var(--bg-card)] rounded-lg border border-gray-700/60 p-3">
          <div className="flex flex-wrap gap-5 text-sm">
            {result.caller_msisdn && (
              <div className="flex items-center gap-2">
                <span className="bg-blue-500/10 text-blue-400 text-[10px] font-bold px-2 py-0.5 rounded-full border border-blue-500/20">B</span>
                <span className="text-gray-500">Log owner:</span>
                <span className="font-mono text-gray-200">{result.caller_msisdn}</span>
              </div>
            )}
            {result.callee_msisdn && (
              <div className="flex items-center gap-2">
                <span className="bg-orange-500/10 text-orange-400 text-[10px] font-bold px-2 py-0.5 rounded-full border border-orange-500/20">A</span>
                <span className="text-gray-500">Remote party:</span>
                <span className="font-mono text-gray-200">{result.callee_msisdn}</span>
              </div>
            )}
          </div>
        </div>
      )}

      {/* ── Secondary Issues ── */}
      {result.secondary_issues && result.secondary_issues.length > 0 && (
        <div className="bg-amber-500/5 border border-amber-500/15 rounded-lg p-4">
          <div className="text-[10px] font-semibold text-amber-400 uppercase tracking-wider mb-2">
            Secondary Issues ({result.secondary_issues.length})
          </div>
          <ul className="space-y-1.5">
            {result.secondary_issues.map((issue, i) => (
              <li key={i} className="text-sm text-gray-300 flex items-start gap-2">
                <span className="text-amber-400 mt-0.5 shrink-0">•</span>
                <span className="break-words">{issue}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* ── PN Timeline (sadece PN akışı olayları) ── */}
      {(() => {
        // Her event type'tan sadece birini al (ilk occurrence)
        const seen = new Set<string>();
        const pnEvents = (result.timeline || []).filter(e => {
          if (!PN_EVENT_TYPES.has(e.event_type)) return false;
          if (seen.has(e.event_type)) return false;
          seen.add(e.event_type);
          return true;
        });
        if (!pnEvents.length) return null;
        return (
          <div className="bg-[var(--bg-card)] rounded-lg border border-gray-700/60 p-4">
            <div className="flex items-start justify-between gap-4 mb-3 flex-wrap">
              <div>
                <div className="text-[10px] font-semibold text-gray-500 uppercase tracking-wider">
                  PN Akış Zinciri
                </div>
                {result.pn_timestamp && (
                  <div className="text-[10px] font-mono text-gray-600 mt-0.5">
                    <span className="text-gray-500 not-italic">PN geldi: </span>
                    {result.pn_timestamp.replace("T", " ").replace(/\.\d+$/, "")}
                  </div>
                )}
              </div>
              {result.room_name && (
                <div className="text-right">
                  <span className="text-[10px] text-gray-600 uppercase tracking-wider">room: </span>
                  <span className="text-[11px] font-mono text-gray-400 break-all">{result.room_name}</span>
                </div>
              )}
            </div>
            <CallTimeline timeline={pnEvents} />
          </div>
        );
      })()}
    </div>
  );

  if (detailMode) {
    return (
      <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-6">
        <div className="text-[10px] text-gray-600 font-mono mb-4 uppercase tracking-wider">
          Session #{index + 1}
        </div>
        {content}
      </div>
    );
  }

  return (
    <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-5">
      {content}
    </div>
  );
}

function StatusCell({ label, value }: { label: string; value: string | null }) {
  const v = (value || "").toLowerCase().replace(/_/g, " ");
  const isGood = ["received", "ready", "connected", "success", "established", "inferred", "normal"].some(g => v.includes(g));
  const isWarn = ["delayed", "checking", "timeout", "gsm", "no answer"].some(w => v.includes(w));
  const isBad  = ["not received", "not found", "missing", "failed", "error", "disconnected", "unreachable"].some(b => v.includes(b));

  const color = isGood
    ? "text-emerald-400 border-emerald-500/20 bg-emerald-500/8"
    : isBad
    ? "text-red-400 border-red-500/20 bg-red-500/8"
    : isWarn
    ? "text-amber-400 border-amber-500/20 bg-amber-500/8"
    : "text-gray-400 border-gray-700 bg-gray-500/8";

  return (
    <div className={`rounded-lg border px-3 py-2 text-center ${color}`}>
      <div className="text-[10px] uppercase tracking-wider opacity-60">{label}</div>
      <div className="text-xs font-semibold mt-0.5">{value ? value.replace(/_/g, " ") : "—"}</div>
    </div>
  );
}

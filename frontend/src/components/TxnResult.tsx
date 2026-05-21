"use client";

import { TxnAnalysisResponse } from "@/lib/api";
import CallTimeline from "./CallTimeline";

interface TxnResultProps {
  data: TxnAnalysisResponse;
}

export default function TxnResult({ data }: TxnResultProps) {
  if (!data.found) {
    return (
      <div className="bg-red-500/10 border border-red-500/30 rounded-xl p-6">
        <h3 className="text-lg font-bold text-red-400 mb-2">txnId Not Found</h3>
        <p className="text-gray-400">{data.error}</p>
      </div>
    );
  }

  const result = data.analysis_result;
  const pnStatus = data.pn_status || "UNKNOWN";
  const pnReceived = pnStatus === "RECEIVED";
  const pnInferred = pnStatus === "INFERRED";
  const pnOk = pnReceived || pnInferred;

  const clsColor =
    data.classification === "CALL_SUCCESS"
      ? "bg-emerald-500/20 text-emerald-400 border-emerald-500/30"
      : (data.classification || "").includes("MISSED") || (data.classification || "").includes("UNREACHABLE")
      ? "bg-slate-500/20 text-slate-400 border-slate-600"
      : "bg-red-500/20 text-red-400 border-red-500/30";

  return (
    <div className="space-y-5">

      {/* ── Header ── */}
      <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-5">
        <div className="flex items-start justify-between gap-4">
          <div className="min-w-0">
            <div className="text-xs text-gray-500 font-mono mb-1">txnId</div>
            <div className="text-sm font-mono text-gray-200 break-all">{data.txn_id}</div>
          </div>
          {data.pn_timestamp && (
            <div className="shrink-0 text-right">
              <div className="text-[10px] text-gray-500 uppercase tracking-wider">PN Time</div>
              <div className="text-xs font-mono text-gray-400 mt-0.5">
                {data.pn_timestamp.replace("T", " ").replace(/\.\d+$/, "")}
              </div>
            </div>
          )}
        </div>

        <div className="mt-3 flex flex-wrap gap-x-6 gap-y-2 text-sm">
          {data.call_ids[0] && (
            <div>
              <span className="text-gray-500">Call ID: </span>
              <span className="font-mono text-blue-400 break-all">{data.call_ids[0]}</span>
            </div>
          )}
          {data.room_names[0] && (
            <div>
              <span className="text-gray-500">Room: </span>
              <span className="font-mono text-purple-400 break-all">{data.room_names[0]}</span>
            </div>
          )}
          {result?.call_direction && (
            <div>
              <span className="text-gray-500">Direction: </span>
              <span className={`font-semibold ${result.call_direction === "incoming" ? "text-cyan-400" : "text-orange-400"}`}>
                {result.call_direction === "incoming" ? "📥 Incoming" : "📤 Outgoing"}
              </span>
            </div>
          )}
        </div>

        {(result?.caller_msisdn || result?.callee_msisdn) && (
          <div className="mt-3 flex flex-wrap gap-6 text-sm border-t border-gray-700/60 pt-3">
            {result.caller_msisdn && (
              <div className="flex items-center gap-2">
                <span className="bg-blue-500/20 text-blue-400 text-[10px] font-bold px-2 py-0.5 rounded-full border border-blue-500/30">B</span>
                <span className="text-gray-400">Log owner:</span>
                <span className="font-mono text-gray-200">{result.caller_msisdn}</span>
              </div>
            )}
            {result.callee_msisdn && (
              <div className="flex items-center gap-2">
                <span className="bg-orange-500/20 text-orange-400 text-[10px] font-bold px-2 py-0.5 rounded-full border border-orange-500/30">A</span>
                <span className="text-gray-400">Remote party:</span>
                <span className="font-mono text-gray-200">{result.callee_msisdn}</span>
              </div>
            )}
          </div>
        )}
      </div>

      {/* ── PN Status ── */}
      <div className={`rounded-xl border p-5 ${
        pnReceived ? "bg-emerald-500/5 border-emerald-500/30"
        : pnInferred ? "bg-blue-500/5 border-blue-500/30"
        : "bg-red-500/5 border-red-500/30"
      }`}>
        <div className={`text-base font-bold ${pnOk ? (pnReceived ? "text-emerald-400" : "text-blue-400") : "text-red-400"}`}>
          {pnReceived ? "✅ Push Notification Received"
            : pnInferred ? "✅ Push Notification Received (inferred from downstream events)"
            : "❌ Push Notification Not Received"}
        </div>
        {data.pn_timestamp && (
          <div className="text-xs text-gray-500 mt-1 font-mono">
            <span className="text-gray-500">PN arrived: </span>
            {data.pn_timestamp.replace("T", " ").replace(/\.\d+$/, "")}
          </div>
        )}
        {!pnReceived && !pnInferred && (
          <div className="mt-2 text-sm text-gray-400">
            Call flow is only shown when a push notification is detected.
          </div>
        )}
      </div>

      {/* ── Call Flow ── */}
      {result?.timeline && result.timeline.length > 0 && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-5">
          <h4 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-4">
            Call Flow
          </h4>
          <CallTimeline timeline={result.timeline} />
        </div>
      )}

      {/* ── Root Cause ── */}
      {data.root_cause && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-5">
          <h4 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-2">Root Cause</h4>
          <p className="text-gray-300 text-sm leading-relaxed">{data.root_cause}</p>
          {data.secondary_issues && data.secondary_issues.length > 0 && (
            <ul className="mt-3 space-y-1">
              {data.secondary_issues.map((issue, i) => (
                <li key={i} className="flex items-start gap-2 text-xs text-gray-400">
                  <span className="text-amber-400 mt-0.5 shrink-0">•</span>
                  <span>{issue}</span>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}

    </div>
  );
}

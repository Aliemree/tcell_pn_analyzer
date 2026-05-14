"use client";

import { TxnAnalysisResponse } from "@/lib/api";
import ClassificationBadge from "./ClassificationBadge";
import CallTimeline from "./CallTimeline";

interface TxnResultProps {
  data: TxnAnalysisResponse;
}

function FlowStatus({ label, value }: { label: string; value: string }) {
  const colorMap: Record<string, string> = {
    CONNECTED: "text-emerald-400",
    READY: "text-emerald-400",
    ACTIVE: "text-emerald-400",
    RECEIVED: "text-emerald-400",
    INFERRED: "text-emerald-400",
    DELAYED_THEN_READY: "text-yellow-400",
    CHECKING: "text-blue-400",
    TIMEOUT: "text-orange-400",
    FAILED: "text-red-400",
    MISSING: "text-red-400",
    NOT_ACTIVE: "text-gray-500",
    NOT_RECEIVED: "text-red-400",
    UNKNOWN: "text-gray-500",
    YES: "text-emerald-400",
    NO: "text-gray-500",
    MISSED: "text-amber-400",
  };
  const color = colorMap[value] || "text-gray-400";
  const icon =
    value === "CONNECTED" || value === "READY" || value === "ACTIVE" || value === "RECEIVED" || value === "INFERRED" || value === "YES"
      ? "✅"
      : value === "DELAYED_THEN_READY"
      ? "⚠️"
      : value === "CHECKING"
      ? "🔄"
      : value === "TIMEOUT"
      ? "⏰"
      : value === "FAILED" || value === "MISSING" || value === "NOT_RECEIVED" || value === "MISSED"
      ? "❌"
      : "—";

  return (
    <div className="bg-[var(--bg-primary)] rounded-lg p-3 border border-gray-700 text-center">
      <div className="text-xs text-gray-500 uppercase tracking-wider mb-1">
        {label}
      </div>
      <div className={`text-sm font-semibold ${color}`}>
        {icon} {value}
      </div>
    </div>
  );
}

export default function TxnResult({ data }: TxnResultProps) {
  if (!data.found) {
    return (
      <div className="bg-red-500/10 border border-red-500/30 rounded-xl p-6">
        <h3 className="text-lg font-bold text-red-400 mb-2">
          txnId Not Found
        </h3>
        <p className="text-gray-400">{data.error}</p>
      </div>
    );
  }

  const flow = data.flow;
  const result = data.analysis_result;
  const classification = data.classification || "UNKNOWN";

  return (
    <div className="space-y-6">
      {/* TXN Header */}
      <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-6">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h3 className="text-xl font-bold text-gray-200">
              TXN Analysis
            </h3>
            <p className="text-sm text-gray-500 font-mono mt-1">
              txnId: {data.txn_id}
            </p>
          </div>
          <ClassificationBadge classification={result?.classification || classification} />
        </div>

        {/* Identifiers */}
        <div className="flex flex-wrap gap-4 text-sm mb-4">
          {data.call_ids.length > 0 && (
            <div>
              <span className="text-gray-500">Call ID: </span>
              <span className="font-mono text-blue-400">
                {data.call_ids[0]}
              </span>
            </div>
          )}
          {data.room_names.length > 0 && (
            <div>
              <span className="text-gray-500">Room: </span>
              <span className="font-mono text-purple-400">
                {data.room_names[0]}
              </span>
            </div>
          )}
          {data.jids.length > 0 && (
            <div>
              <span className="text-gray-500">JID: </span>
              <span className="font-mono text-cyan-400">
                {data.jids[0]}
              </span>
            </div>
          )}
        </div>

        {/* Call Info Row: Duration + Direction */}
        <div className="flex flex-wrap gap-4 text-sm mb-4">
          {result?.call_duration_sec != null && result.call_duration_sec > 0 && (
            <div className="flex items-center gap-1.5">
              <span className="text-gray-500">⏱ Süre:</span>
              <span className="font-semibold text-emerald-400">
                {result.call_duration_sec >= 60
                  ? `${Math.floor(result.call_duration_sec / 60)}dk ${Math.round(result.call_duration_sec % 60)}sn`
                  : `${Math.round(result.call_duration_sec)}sn`}
              </span>
            </div>
          )}
          {result?.call_direction && (
            <div className="flex items-center gap-1.5">
              <span className="text-gray-500">
                {result.call_direction === "incoming" ? "📥" : "📤"} Yön:
              </span>
              <span className={`font-semibold ${result.call_direction === "incoming" ? "text-cyan-400" : "text-orange-400"}`}>
                {result.call_direction === "incoming" ? "Gelen Çağrı" : "Giden Çağrı"}
              </span>
            </div>
          )}
        </div>

        {/* Client A / Client B */}
        {(result?.caller_msisdn || result?.callee_msisdn) && (
          <div className="bg-[var(--bg-primary)] rounded-lg border border-gray-700 p-3 mb-4">
            <div className="flex flex-wrap gap-6 text-sm">
              {result?.caller_msisdn && (
                <div className="flex items-center gap-2">
                  <span className="bg-blue-500/20 text-blue-400 text-[10px] font-bold px-2 py-0.5 rounded-full border border-blue-500/30">
                    B
                  </span>
                  <span className="text-gray-400">Log Sahibi:</span>
                  <span className="font-mono text-gray-200 font-semibold">
                    {result.caller_msisdn}
                  </span>
                </div>
              )}
              {result?.callee_msisdn && (
                <div className="flex items-center gap-2">
                  <span className="bg-orange-500/20 text-orange-400 text-[10px] font-bold px-2 py-0.5 rounded-full border border-orange-500/30">
                    A
                  </span>
                  <span className="text-gray-400">Karşı Taraf:</span>
                  <span className="font-mono text-gray-200 font-semibold">
                    {result.callee_msisdn}
                  </span>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Stats */}
        <div className="flex gap-4 text-xs text-gray-500">
          <span>Context Lines: {data.context_lines_count}</span>
          <span>Events: {data.total_events}</span>
          {data.pn_timestamp && (
            <span>PN at: {data.pn_timestamp}</span>
          )}
        </div>
      </div>

      {/* PN Status */}
      <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-6">
        <h4 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-3">
          🔔 PN Status
        </h4>
        <div
          className={`text-lg font-bold ${
            data.pn_status === "RECEIVED" || data.pn_status === "INFERRED"
              ? "text-emerald-400"
              : "text-red-400"
          }`}
        >
          {data.pn_status === "RECEIVED"
            ? "✅ Push Notification Received"
            : data.pn_status === "INFERRED"
            ? "✅ Push Notification Received (inferred from downstream events)"
            : "❌ Push Notification NOT Received"}
        </div>
        {data.pn_timestamp && (
          <p className="text-sm text-gray-500 mt-1">
            T0 = {data.pn_timestamp}
          </p>
        )}
      </div>

      {/* Flow Status Grid */}
      {flow && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-6">
          <h4 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-3">
            🔁 Flow
          </h4>
          <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-5 gap-3">
            <FlowStatus label="App Wake" value={flow.app_wake ? "ACTIVE" : "NOT_ACTIVE"} />
            <FlowStatus label="Token" value={flow.token} />
            <FlowStatus label="XMPP" value={flow.xmpp} />
            <FlowStatus label="Ringing" value={flow.ringing ? "YES" : "NO"} />
            <FlowStatus label="Answered" value={flow.call_answered ? "YES" : "NO"} />
            <FlowStatus label="Conference" value={flow.conference_joined ? "CONNECTED" : "NOT_ACTIVE"} />
            <FlowStatus label="ICE" value={flow.ice} />
            <FlowStatus label="Media" value={flow.media} />
            <FlowStatus label="Jingle" value={flow.jingle_timeout ? "TIMEOUT" : "—"} />
            <FlowStatus label="JS Crash" value={flow.js_crash ? "FAILED" : "—"} />
          </div>
        </div>
      )}

      {/* Root Cause */}
      <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-6">
        <h4 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-3">
          🧠 Root Cause
        </h4>
        <p className="text-gray-300">{data.root_cause}</p>
      </div>

      {/* Classification */}
      <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-6">
        <div className="flex items-center justify-between">
          <div>
            <h4 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-2">
              📌 Final Decision
            </h4>
            <span className="text-lg font-bold text-white">
              {classification}
            </span>
          </div>
        </div>
      </div>

      {/* Summary */}
      {data.summary && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-6">
          <h4 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-3">
            📋 Summary
          </h4>
          <p className="text-gray-300 leading-relaxed">{data.summary}</p>
        </div>
      )}

      {/* Secondary Issues */}
      {data.secondary_issues && data.secondary_issues.length > 0 && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-6">
          <h4 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-3">
            ⚠️ Secondary Issues ({data.secondary_issues.length})
          </h4>
          <ul className="space-y-2">
            {data.secondary_issues.map((issue, i) => (
              <li key={i} className="flex items-start gap-2 text-sm text-gray-300">
                <span className="text-amber-400 mt-0.5">•</span>
                <span>{issue}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Timeline */}
      {result && result.timeline.length > 0 && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-6">
          <h4 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-4">
            ⏱️ Timeline (T0 = PN alınma anı)
          </h4>
          <CallTimeline timeline={result.timeline} />
        </div>
      )}
    </div>
  );
}

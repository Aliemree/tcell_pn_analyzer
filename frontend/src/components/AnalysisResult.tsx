"use client";

import { useState } from "react";
import { AnalysisResult } from "@/lib/api";
import ClassificationBadge from "./ClassificationBadge";
import CallTimeline from "./CallTimeline";

interface AnalysisResultCardProps {
  result: AnalysisResult;
  index: number;
}

export default function AnalysisResultCard({
  result,
  index,
}: AnalysisResultCardProps) {
  const [expanded, setExpanded] = useState(true);
  const [tab, setTab] = useState<"visual" | "report">("visual");

  return (
    <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 overflow-hidden">
      {/* Header */}
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full px-6 py-4 flex items-center justify-between hover:bg-white/5 transition-colors"
      >
        <div className="flex items-center gap-4">
          <span className="text-lg font-bold text-gray-400">
            #{index + 1}
          </span>
          <ClassificationBadge classification={result.classification} />
          <div className="flex items-center gap-3 text-sm text-gray-400">
            <span>📱 {result.platform}</span>
            {result.call_duration_sec && (
              <span>⏱ {Math.round(result.call_duration_sec)}s</span>
            )}
            <span>📊 {result.event_count} events</span>
          </div>
        </div>
        <svg
          className={`w-5 h-5 text-gray-400 transition-transform ${
            expanded ? "rotate-180" : ""
          }`}
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M19 9l-7 7-7-7"
          />
        </svg>
      </button>

      {expanded && (
        <div className="px-6 pb-6 space-y-6">
          {/* Tab Switcher */}
          <div className="flex gap-2 border-b border-gray-700 pb-2">
            <button
              onClick={() => setTab("visual")}
              className={`px-4 py-1.5 text-sm rounded-t-lg transition-colors ${
                tab === "visual"
                  ? "bg-blue-500/20 text-blue-400 border-b-2 border-blue-400"
                  : "text-gray-400 hover:text-gray-200"
              }`}
            >
              Visual Analysis
            </button>
            <button
              onClick={() => setTab("report")}
              className={`px-4 py-1.5 text-sm rounded-t-lg transition-colors ${
                tab === "report"
                  ? "bg-blue-500/20 text-blue-400 border-b-2 border-blue-400"
                  : "text-gray-400 hover:text-gray-200"
              }`}
            >
              Structured Report
            </button>
          </div>

          {tab === "visual" ? (
            <>
              {/* Status Grid */}
              <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
                <StatusCell label="PN" value={result.pn_status} />
                <StatusCell label="Token" value={result.token_status} />
                <StatusCell label="XMPP" value={result.xmpp_status} />
                <StatusCell label="ICE" value={result.ice_status} />
                <StatusCell label="Final" value={result.final_state} />
              </div>

              {/* Identifiers */}
              <div className="flex flex-wrap gap-6 text-sm">
                {result.call_id && (
                  <div>
                    <span className="text-gray-500">Call ID: </span>
                    <span className="font-mono text-blue-400">
                      {result.call_id}
                    </span>
                  </div>
                )}
                {result.room_name && (
                  <div>
                    <span className="text-gray-500">Room: </span>
                    <span className="font-mono text-blue-400">
                      {result.room_name}
                    </span>
                  </div>
                )}
                {result.call_duration_sec != null && result.call_duration_sec > 0 && (
                  <div>
                    <span className="text-gray-500">⏱ Süre: </span>
                    <span className="font-semibold text-emerald-400">
                      {result.call_duration_sec >= 60
                        ? `${Math.floor(result.call_duration_sec / 60)}dk ${Math.round(result.call_duration_sec % 60)}sn`
                        : `${Math.round(result.call_duration_sec)}sn`}
                    </span>
                  </div>
                )}
                {result.call_direction && (
                  <div>
                    <span className="text-gray-500">
                      {result.call_direction === "incoming" ? "📥" : "📤"}{" "}
                    </span>
                    <span className={`font-semibold ${result.call_direction === "incoming" ? "text-cyan-400" : "text-orange-400"}`}>
                      {result.call_direction === "incoming" ? "Gelen" : "Giden"}
                    </span>
                  </div>
                )}
                {result.time_range && (
                  <div>
                    <span className="text-gray-500">Time: </span>
                    <span className="font-mono text-gray-300 text-xs">
                      {result.time_range}
                    </span>
                  </div>
                )}
              </div>

              {/* Client A / Client B */}
              {(result.caller_msisdn || result.callee_msisdn) && (
                <div className="bg-[var(--bg-primary)] rounded-lg border border-gray-700 p-3">
                  <div className="flex flex-wrap gap-6 text-sm">
                    {result.caller_msisdn && (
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
                    {result.callee_msisdn && (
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

              {/* Root Cause */}
              <div className="bg-[var(--bg-secondary)] rounded-lg p-4">
                <h4 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-2">
                  Root Cause
                </h4>
                <p className="text-gray-200">{result.root_cause}</p>
              </div>

              {/* Secondary Issues */}
              {result.secondary_issues && result.secondary_issues.length > 0 && (
                <div className="bg-amber-500/10 border border-amber-500/30 rounded-lg p-4">
                  <h4 className="text-sm font-semibold text-amber-400 uppercase tracking-wider mb-2">
                    Secondary Issues ({result.secondary_issues.length})
                  </h4>
                  <ul className="space-y-1">
                    {result.secondary_issues.map((issue, i) => (
                      <li key={i} className="text-sm text-gray-200 flex items-start gap-2">
                        <span className="text-amber-400 mt-0.5">⚠</span>
                        <span>{issue}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Timeline */}
              <div>
                <h4 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-3">
                  Call Timeline
                </h4>
                <CallTimeline timeline={result.timeline} />
              </div>

              {/* AI Explanation */}
              <div className="bg-blue-500/10 border border-blue-500/30 rounded-lg p-4">
                <h4 className="text-sm font-semibold text-blue-400 uppercase tracking-wider mb-2">
                  Analysis Explanation
                </h4>
                <p className="text-gray-200 leading-relaxed text-sm">
                  {result.explanation}
                </p>
              </div>
            </>
          ) : (
            /* Structured Text Report */
            <div className="bg-[var(--bg-secondary)] rounded-lg p-5 overflow-x-auto">
              <pre className="text-sm text-gray-200 whitespace-pre-wrap font-mono leading-relaxed">
                {result.structured_report || "No structured report available."}
              </pre>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function StatusCell({ label, value }: { label: string; value: string | null }) {
  const v = (value || "Unknown").toLowerCase().replace(/_/g, " ");
  const isGood = ["received", "ready", "connected", "success", "completed", "established", "stable", "no crash", "inferred"].some(g => v.includes(g));
  const isWarn = ["delayed", "checking", "reconnecting", "changed", "not started", "timeout"].some(w => v.includes(w));
  const isBad = ["not received", "not found", "missing", "failed", "crash detected", "disconnected", "socket failure", "dns failure"].some(b => v.includes(b));
  const color = isGood
    ? "text-emerald-400 border-emerald-500/30 bg-emerald-500/10"
    : isBad
    ? "text-red-400 border-red-500/30 bg-red-500/10"
    : isWarn
    ? "text-amber-400 border-amber-500/30 bg-amber-500/10"
    : "text-gray-400 border-gray-600 bg-gray-500/10";

  const displayValue = value ? value.replace(/_/g, " ") : "—";

  return (
    <div className={`rounded-lg border px-3 py-2 text-center ${color}`}>
      <div className="text-xs uppercase tracking-wider opacity-70">{label}</div>
      <div className="text-sm font-semibold mt-0.5">{displayValue}</div>
    </div>
  );
}

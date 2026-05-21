"use client";

import { TxnAnalysisResponse, PnPhaseTimings } from "@/lib/api";

function fmtMs(ms: number | null): string {
  if (ms === null) return "—";
  if (ms < 1000) return `${ms}ms`;
  return `${(ms / 1000).toFixed(1)}s`;
}

function PnPipeline({ timings }: { timings: PnPhaseTimings }) {
  const tokenLabel = timings.token_not_received
    ? "Token Alınamadı"
    : timings.token_was_delayed
    ? "Token Hazır (gecikmeli)"
    : "Token Hazır";

  const tokenColor = timings.token_not_received
    ? "text-red-400"
    : timings.token_was_delayed
    ? "text-yellow-400"
    : "text-emerald-400";

  const phases: { label: string; ms: number | null; color?: string; badge?: string }[] = [
    { label: "PN Alındı",     ms: 0,                           color: "text-blue-400" },
    { label: "handleInitiate",ms: timings.initiate_received_ms },
    { label: "Token Kontrol", ms: timings.token_check_ms,
      badge: timings.token_check_ms !== null ? "hasToken: false" : undefined,
    },
    { label: tokenLabel,      ms: timings.token_ready_ms,      color: tokenColor,
      badge: timings.token_was_delayed && !timings.token_not_received ? "⚠ gecikmeli" : undefined,
    },
  ];

  return (
    <div>
      <div className="text-xs text-gray-500 mb-3 font-mono"><span className="text-gray-500">PN geldi: </span>{timings.pn_received_at}</div>
      <div className="space-y-1">
        {phases.map(({ label, ms, color, badge }, i) => {
          const missing = ms === null;
          return (
            <div
              key={i}
              className={`flex items-center gap-3 py-2 px-3 rounded-lg ${
                missing ? "opacity-35" : "bg-[var(--bg-primary)]"
              }`}
            >
              <span className={`text-sm ${missing ? "text-gray-600" : color || "text-emerald-400"}`}>
                {missing ? "○" : "●"}
              </span>
              <span className={`text-sm w-40 ${missing ? "text-gray-500" : "text-gray-200"}`}>
                {label}
              </span>
              <span className={`text-sm font-mono font-semibold tabular-nums min-w-[64px] ${
                missing ? "text-gray-600" : color || "text-gray-200"
              }`}>
                {i === 0 ? "+0ms" : `+${fmtMs(ms)}`}
              </span>
              {badge && !missing && (
                <span className={`text-xs rounded px-1.5 py-0.5 border ${
                  badge.includes("⚠")
                    ? "bg-yellow-400/20 text-yellow-400 border-yellow-400/30"
                    : "bg-gray-700 text-gray-400 border-gray-600"
                }`}>
                  {badge}
                </span>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}

interface TxnResultProps {
  data: TxnAnalysisResponse;
}

export default function TxnResult({ data }: TxnResultProps) {
  if (!data.found) {
    return (
      <div className="bg-red-500/10 border border-red-500/30 rounded-xl p-6">
        <h3 className="text-lg font-bold text-red-400 mb-2">txnId Bulunamadı</h3>
        <p className="text-gray-400">{data.error}</p>
      </div>
    );
  }

  const result = data.analysis_result;
  const pnStatus = data.pn_status || "UNKNOWN";
  const pnReceived = pnStatus === "RECEIVED";
  const pnInferred = pnStatus === "INFERRED";
  const pnOk = pnReceived || pnInferred;

  return (
    <div className="space-y-5">

      {/* ── Header ── */}
      <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-5">
        <div className="flex items-start justify-between gap-4">
          <div className="min-w-0">
            <div className="text-xs text-gray-500 font-mono mb-1">txnId</div>
            <div className="text-sm font-mono text-gray-200 truncate">{data.txn_id}</div>
          </div>
          {/* Classification badge */}
          {data.classification && (
            <span className={`shrink-0 text-xs font-bold px-3 py-1 rounded-full border ${
              data.classification === "CALL_SUCCESS"
                ? "bg-emerald-500/20 text-emerald-400 border-emerald-500/30"
                : data.classification.includes("DELAY") || data.classification.includes("TOKEN")
                ? "bg-yellow-500/20 text-yellow-400 border-yellow-500/30"
                : "bg-red-500/20 text-red-400 border-red-500/30"
            }`}>
              {data.classification}
            </span>
          )}
        </div>

        <div className="mt-3 flex flex-wrap gap-x-6 gap-y-1 text-sm">
          {data.call_ids[0] && (
            <div>
              <span className="text-gray-500">Call ID: </span>
              <span className="font-mono text-blue-400">{data.call_ids[0]}</span>
            </div>
          )}
          {data.room_names[0] && (
            <div>
              <span className="text-gray-500">Room: </span>
              <span className="font-mono text-purple-400 truncate max-w-[240px] inline-block align-bottom" title={data.room_names[0]}>
                {data.room_names[0]}
              </span>
            </div>
          )}
          {result?.call_direction && (
            <div>
              <span className="text-gray-500">Yön: </span>
              <span className={`font-semibold ${result.call_direction === "incoming" ? "text-cyan-400" : "text-orange-400"}`}>
                {result.call_direction === "incoming" ? "📥 Gelen" : "📤 Giden"}
              </span>
            </div>
          )}
        </div>

        {(result?.caller_msisdn || result?.callee_msisdn) && (
          <div className="mt-3 flex flex-wrap gap-6 text-sm border-t border-gray-700/60 pt-3">
            {result.caller_msisdn && (
              <div className="flex items-center gap-2">
                <span className="bg-blue-500/20 text-blue-400 text-[10px] font-bold px-2 py-0.5 rounded-full border border-blue-500/30">B</span>
                <span className="text-gray-400">Log sahibi:</span>
                <span className="font-mono text-gray-200">{result.caller_msisdn}</span>
              </div>
            )}
            {result.callee_msisdn && (
              <div className="flex items-center gap-2">
                <span className="bg-orange-500/20 text-orange-400 text-[10px] font-bold px-2 py-0.5 rounded-full border border-orange-500/30">A</span>
                <span className="text-gray-400">Karşı taraf:</span>
                <span className="font-mono text-gray-200">{result.callee_msisdn}</span>
              </div>
            )}
          </div>
        )}
      </div>

      {/* ── PN Durumu ── */}
      <div className={`rounded-xl border p-5 ${
        pnReceived ? "bg-emerald-500/5 border-emerald-500/30"
        : pnInferred ? "bg-blue-500/5 border-blue-500/30"
        : "bg-red-500/5 border-red-500/30"
      }`}>
        <div className={`text-base font-bold ${pnOk ? (pnReceived ? "text-emerald-400" : "text-blue-400") : "text-red-400"}`}>
          {pnReceived ? "✅ Push Notification Alındı"
            : pnInferred ? "✅ Push Notification Alındı (downstream olaylardan çıkarıldı)"
            : "❌ Push Notification Alınamadı"}
        </div>
        {data.pn_timestamp && (
          <div className="text-xs text-gray-500 mt-1 font-mono"><span className="text-gray-500">PN geldi: </span>{data.pn_timestamp}</div>
        )}
        {!pnReceived && !pnInferred && (
          <div className="mt-2 text-sm text-gray-400">
            PN akış zinciri yalnızca PN gerçekten tespit edildiğinde hesaplanır.
          </div>
        )}
      </div>

      {/* ── PN Akış Zinciri (sadece RECEIVED) ── */}
      {data.pn_phase_timings && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-5">
          <h4 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-4">
            PN Akış Zinciri
          </h4>
          <PnPipeline timings={data.pn_phase_timings} />
        </div>
      )}

      {/* ── Sonuç ── */}
      {data.root_cause && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-5">
          <h4 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-2">Sonuç</h4>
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

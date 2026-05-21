"use client";

import { useEffect, useState } from "react";
import { HistoryEntry, getHistory } from "@/lib/api";
import Link from "next/link";
import ClassificationBadge from "@/components/ClassificationBadge";

interface Stats {
  total: number;
  success: number;
  fail: number;
  pnReceived: number;
  pnFailed: number;
  byClassification: Record<string, number>;
  byMode: Record<string, number>;
  recentErrors: HistoryEntry[];
}

function computeStats(entries: HistoryEntry[]): Stats {
  const stats: Stats = {
    total: entries.length,
    success: 0,
    fail: 0,
    pnReceived: 0,
    pnFailed: 0,
    byClassification: {},
    byMode: {},
    recentErrors: [],
  };

  for (const e of entries) {
    const cls = (e.classification || "UNKNOWN").toUpperCase();
    const pn = (e.pn_status || "").toUpperCase();

    if (cls.includes("SUCCESS") || cls.includes("NORMAL_USER")) stats.success++;
    else stats.fail++;

    if (pn === "RECEIVED" || pn === "INFERRED") stats.pnReceived++;
    else if (pn === "NOT_FOUND" || pn === "NOT_RECEIVED") stats.pnFailed++;

    stats.byClassification[cls] = (stats.byClassification[cls] || 0) + 1;
    const mode = e.mode || "unknown";
    stats.byMode[mode] = (stats.byMode[mode] || 0) + 1;
  }

  stats.recentErrors = entries
    .filter((e) => {
      const c = (e.classification || "").toUpperCase();
      return (
        !c.includes("SUCCESS") &&
        !c.includes("NORMAL_USER") &&
        !c.includes("UNKNOWN")
      );
    })
    .slice(0, 5);

  return stats;
}

function StatCard({
  label,
  value,
  sub,
  color = "blue",
}: {
  label: string;
  value: string | number;
  sub?: string;
  color?: "blue" | "green" | "red" | "amber" | "gray";
}) {
  const colors = {
    blue: "border-blue-500/30 bg-blue-500/10 text-blue-400",
    green: "border-emerald-500/30 bg-emerald-500/10 text-emerald-400",
    red: "border-red-500/30 bg-red-500/10 text-red-400",
    amber: "border-amber-500/30 bg-amber-500/10 text-amber-400",
    gray: "border-gray-600 bg-gray-500/10 text-gray-400",
  };
  return (
    <div className={`rounded-xl border p-5 ${colors[color]}`}>
      <div className="text-xs uppercase tracking-wider opacity-70 mb-1">
        {label}
      </div>
      <div className="text-3xl font-black">{value}</div>
      {sub && <div className="text-xs opacity-60 mt-1">{sub}</div>}
    </div>
  );
}

function BarChart({
  data,
  maxVal,
}: {
  data: [string, number][];
  maxVal: number;
}) {
  return (
    <div className="space-y-2">
      {data.map(([label, count]) => {
        const pct = maxVal > 0 ? (count / maxVal) * 100 : 0;
        const isSuccess =
          label.includes("SUCCESS") || label.includes("NORMAL_USER");
        const isFail =
          label.includes("FAILURE") ||
          label.includes("CRASH") ||
          label.includes("PN_FAIL");
        const barColor = isSuccess
          ? "bg-emerald-500"
          : isFail
          ? "bg-red-500"
          : "bg-blue-500";
        return (
          <div key={label} className="flex items-center gap-3 text-sm">
            <div className="w-44 text-gray-400 truncate text-xs font-mono">
              {label.replace(/_/g, " ")}
            </div>
            <div className="flex-1 bg-gray-800 rounded-full h-2 overflow-hidden">
              <div
                className={`h-2 rounded-full transition-all ${barColor}`}
                style={{ width: `${pct}%` }}
              />
            </div>
            <div className="w-6 text-right text-gray-300 text-xs font-bold">
              {count}
            </div>
          </div>
        );
      })}
    </div>
  );
}

export default function DashboardPage() {
  const [entries, setEntries] = useState<HistoryEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getHistory(100)
      .then((d) => {
        setEntries(d.history);
        setLoading(false);
      })
      .catch((err) => {
        setError(err.message);
        setLoading(false);
      });
  }, []);

  const stats = computeStats(entries);
  const successRate = stats.total > 0 ? Math.round((stats.success / stats.total) * 100) : 0;
  const topClassifications = Object.entries(stats.byClassification).sort((a, b) => b[1] - a[1]).slice(0, 8);
  const maxCount = topClassifications[0]?.[1] || 1;

  return (
    <div className="flex-1 overflow-y-auto">
    <main className="max-w-6xl mx-auto px-4 py-8">

      {/* Loading */}
      {loading && (
        <div className="flex items-center justify-center py-20">
          <div className="text-gray-400 animate-pulse">Loading dashboard...</div>
        </div>
      )}

      {/* Error */}
      {error && (
        <div className="bg-red-500/10 border border-red-500/30 rounded-lg p-4 text-red-400">
          {error}
        </div>
      )}

      {/* Empty */}
      {!loading && !error && entries.length === 0 && (
        <div className="text-center py-10">
          <div className="text-6xl mb-4">📊</div>
          <h2 className="text-2xl font-bold text-gray-300 mb-2">No analyses yet</h2>
          <p className="text-gray-500 mb-6">Run your first analysis to populate dashboard data.</p>
          <Link href="/" className="px-6 py-3 bg-blue-600 hover:bg-blue-500 text-white rounded-xl font-semibold transition-colors">
            🔍 New Analysis
          </Link>
        </div>
      )}

      {/* Main content — only when data is loaded */}
      {!loading && !error && entries.length > 0 && (
        <>
          {/* Page header */}
          <div className="mb-8">
            <h1 className="text-2xl font-bold text-gray-200">📊 Dashboard</h1>
            <p className="text-gray-500 text-sm mt-1">
              Based on {entries.length} recent analyses — live
            </p>
          </div>

          {/* Stat cards */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
            <StatCard label="Total Analyses" value={stats.total} color="blue" />
            <StatCard
              label="Success Rate"
              value={`${successRate}%`}
              sub={`${stats.success} successful`}
              color={successRate >= 70 ? "green" : successRate >= 40 ? "amber" : "red"}
            />
            <StatCard label="Failed" value={stats.fail} sub="cases" color={stats.fail > 0 ? "red" : "gray"} />
            <StatCard label="PN Detected" value={stats.pnReceived} sub={`${stats.pnFailed} not found`} color="amber" />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
            {/* Classification breakdown */}
            <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-6">
              <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-4">
                Classification Distribution
              </h2>
              <BarChart data={topClassifications} maxVal={maxCount} />
            </div>

            {/* Recent errors */}
            <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-6">
              <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-4">
                Recent Failed Cases
              </h2>
              {stats.recentErrors.length === 0 ? (
                <div className="text-gray-500 text-sm">No failed cases found.</div>
              ) : (
                <div className="space-y-3">
                  {stats.recentErrors.map((e) => (
                    <div
                      key={e.id}
                      className="flex items-start justify-between gap-3 pb-3 border-b border-gray-700/50 last:border-0 last:pb-0"
                    >
                      <div className="flex-1 min-w-0">
                        <ClassificationBadge classification={e.classification || "UNKNOWN"} />
                        <p className="text-xs text-gray-500 mt-1 truncate">
                          {e.summary || e.filename || "—"}
                        </p>
                        <p className="text-xs text-gray-600 mt-0.5">
                          {new Date(e.created_at).toLocaleString("en-US")}
                        </p>
                      </div>
                      {e.pn_status && (
                        <span className={`text-xs px-1.5 py-0.5 rounded-full border shrink-0 ${
                          e.pn_status === "RECEIVED"
                            ? "border-emerald-500/30 text-emerald-400 bg-emerald-500/10"
                            : e.pn_status === "INFERRED"
                            ? "border-blue-500/30 text-blue-400 bg-blue-500/10"
                            : "border-red-500/30 text-red-400 bg-red-500/10"
                        }`}>
                          {e.pn_status}
                        </span>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Mode breakdown */}
          <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-6 mb-8">
            <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-4">
              Analysis Mode
            </h2>
            <div className="flex flex-wrap gap-4">
              {Object.entries(stats.byMode).map(([mode, count]) => (
                <div key={mode} className="px-4 py-3 bg-[var(--bg-secondary)] rounded-lg border border-gray-700 text-center">
                  <div className="text-xl font-bold text-gray-200">{count}</div>
                  <div className="text-xs text-gray-500 capitalize mt-0.5">{mode} mode</div>
                </div>
              ))}
            </div>
          </div>

          {/* CTA */}
          <div className="flex gap-3">
            <Link href="/" className="px-5 py-2.5 bg-blue-600 hover:bg-blue-500 text-white rounded-xl font-semibold text-sm transition-colors">
              🔍 New Analysis
            </Link>
            <Link href="/history" className="px-5 py-2.5 bg-[var(--bg-secondary)] hover:bg-gray-700 text-gray-300 rounded-xl font-semibold text-sm transition-colors border border-gray-700">
              📋 Full History
            </Link>
          </div>
        </>
      )}
    </main>
    </div>
  );
}

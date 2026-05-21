"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { HistoryEntry, getHistory, getReport } from "@/lib/api";
import ClassificationBadge from "@/components/ClassificationBadge";

export default function ReportsPage() {
  const [entries, setEntries] = useState<HistoryEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [reportType, setReportType] = useState<"executive" | "technical">("executive");
  const [reportContent, setReportContent] = useState("");
  const [reportLoading, setReportLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getHistory(100)
      .then((d) => { setEntries(d.history); setLoading(false); })
      .catch(() => setLoading(false));
  }, []);

  const loadReport = async (id: number, type: "executive" | "technical") => {
    setSelectedId(id);
    setReportType(type);
    setReportLoading(true);
    setError(null);
    setReportContent("");
    try {
      const data = await getReport(id, type);
      setReportContent(data.content || "Report content is empty.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load report.");
    }
    setReportLoading(false);
  };

  const downloadReport = () => {
    if (!reportContent) return;
    const blob = new Blob([reportContent], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `report_${selectedId}_${reportType}.md`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  return (
    <main className="max-w-6xl mx-auto px-4 py-8">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-gray-100">📄 Reports</h1>
        <p className="text-gray-500 text-sm mt-1">
          Generate and download Markdown reports from past analyses.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Analysis list */}
        <div className="lg:col-span-1">
          <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 overflow-hidden">
            <div className="px-4 py-3 border-b border-gray-700">
              <h2 className="text-sm font-semibold text-gray-400">Analyses</h2>
            </div>
            {loading ? (
              <div className="p-6 text-center">
                <div className="inline-block w-6 h-6 border-2 border-blue-500 border-t-transparent rounded-full animate-spin" />
              </div>
            ) : entries.length === 0 ? (
              <div className="p-6 text-center text-gray-500 text-sm">
                No analyses yet.
                <Link href="/" className="block mt-2 text-blue-400 hover:underline">New Analysis →</Link>
              </div>
            ) : (
              <div className="divide-y divide-gray-700/50 max-h-[600px] overflow-y-auto">
                {entries.map((entry) => (
                  <div
                    key={entry.id}
                    className={`px-4 py-3 cursor-pointer transition-colors ${
                      selectedId === entry.id ? "bg-blue-500/10" : "hover:bg-white/5"
                    }`}
                    onClick={() => loadReport(entry.id, reportType)}
                  >
                    <div className="flex items-center justify-between mb-1">
                      <span className="text-xs text-gray-500 font-mono">#{entry.id}</span>
                      <span className="text-xs text-gray-600">
                        {entry.created_at ? new Date(entry.created_at + "Z").toLocaleDateString("en-US") : ""}
                      </span>
                    </div>
                    <div className="flex items-center gap-2">
                      {entry.classification && <ClassificationBadge classification={entry.classification} />}
                    </div>
                    <p className="text-xs text-gray-500 mt-1 truncate">{entry.filename || entry.txn_id || "—"}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Right: Report viewer */}
        <div className="lg:col-span-2">
          <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 overflow-hidden">
            {/* Report type selector */}
            <div className="flex items-center justify-between px-4 py-3 border-b border-gray-700">
              <div className="flex gap-2">
                <button
                  onClick={() => { if (selectedId) loadReport(selectedId, "executive"); else setReportType("executive"); }}
                  className={`px-3 py-1.5 text-xs font-medium rounded-lg transition-colors ${
                    reportType === "executive" ? "bg-blue-500/20 text-blue-400 border border-blue-500/30" : "text-gray-400 hover:text-gray-200"
                  }`}
                >
                  📋 Executive Summary
                </button>
                <button
                  onClick={() => { if (selectedId) loadReport(selectedId, "technical"); else setReportType("technical"); }}
                  className={`px-3 py-1.5 text-xs font-medium rounded-lg transition-colors ${
                    reportType === "technical" ? "bg-purple-500/20 text-purple-400 border border-purple-500/30" : "text-gray-400 hover:text-gray-200"
                  }`}
                >
                  ⚙️ Technical Report
                </button>
              </div>
              {reportContent && (
                <button
                  onClick={downloadReport}
                  className="px-3 py-1.5 text-xs font-medium bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg transition-colors"
                >
                  ⬇️ Download
                </button>
              )}
            </div>

            {/* Content */}
            <div className="p-6 min-h-[500px] max-h-[700px] overflow-y-auto">
              {!selectedId && !reportLoading && (
                <div className="text-center py-16 text-gray-500">
                  <p className="text-4xl mb-3">📄</p>
                  <p className="text-sm">Select an analysis from the left panel to generate a report.</p>
                </div>
              )}
              {reportLoading && (
                <div className="text-center py-16">
                  <div className="inline-block w-6 h-6 border-2 border-blue-500 border-t-transparent rounded-full animate-spin" />
                  <p className="text-gray-500 text-sm mt-3">Generating report...</p>
                </div>
              )}
              {error && (
                <div className="bg-red-500/10 border border-red-500/30 rounded-lg p-4">
                  <p className="text-red-400 text-sm">{error}</p>
                </div>
              )}
              {reportContent && !reportLoading && (
                <pre className="whitespace-pre-wrap text-sm text-gray-300 font-mono leading-relaxed">
                  {reportContent}
                </pre>
              )}
            </div>
          </div>
        </div>
      </div>
    </main>
  );
}

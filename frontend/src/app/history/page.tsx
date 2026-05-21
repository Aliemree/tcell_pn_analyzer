"use client";

import { useEffect, useState, useCallback } from "react";
import { HistoryEntry, getHistory, deleteHistory } from "@/lib/api";
import Link from "next/link";

const CLASSIFICATIONS = [
  "ALL",
  "PN_FAILURE",
  "RACE_CONDITION",

  "XMPP_FAILURE",
  "ICE_FAILURE",
  "MEDIA_FAILURE",
  "NETWORK_FAILURE",
  "CLIENT_CRASH",
  "GSM_CONFLICT",
  "CALL_SUCCESS",
  "CALL_MISSED",
  "UNKNOWN_FAILURE",
  "DTLS_FAILURE",
];

function classificationColor(c: string | null): string {
  if (!c) return "text-gray-400";
  const upper = c.toUpperCase();
  if (upper.includes("SUCCESS") || upper.includes("NORMAL_USER"))
    return "text-emerald-400";
  if (
    upper.includes("CRASH") ||
    upper.includes("MEDIA_FAILURE") ||
    upper.includes("PN_FAILURE") ||
    upper.includes("NETWORK") ||
    upper.includes("XMPP") ||
    upper.includes("ICE_FAILURE") ||
    upper.includes("DTLS")
  )
    return "text-red-400";
  if (
    upper.includes("TOKEN") ||
    upper.includes("RACE") ||
    upper.includes("GSM") ||
    upper.includes("MISSED")
  )
    return "text-yellow-400";
  return "text-gray-300";
}

function classificationBg(c: string | null): string {
  if (!c) return "bg-gray-500/10 border-gray-600";
  const upper = c.toUpperCase();
  if (upper.includes("SUCCESS") || upper.includes("NORMAL_USER"))
    return "bg-emerald-500/10 border-emerald-500/30";
  if (
    upper.includes("CRASH") ||
    upper.includes("MEDIA_FAILURE") ||
    upper.includes("PN_FAILURE") ||
    upper.includes("NETWORK") ||
    upper.includes("XMPP") ||
    upper.includes("ICE_FAILURE") ||
    upper.includes("DTLS")
  )
    return "bg-red-500/10 border-red-500/30";
  if (
    upper.includes("TOKEN") ||
    upper.includes("RACE") ||
    upper.includes("GSM") ||
    upper.includes("MISSED")
  )
    return "bg-yellow-500/10 border-yellow-500/30";
  return "bg-gray-500/10 border-gray-600";
}

function pnBadge(pn: string | null) {
  if (!pn) return null;
  const upper = pn.toUpperCase();
  if (upper === "RECEIVED")
    return (
      <span className="px-2 py-0.5 text-xs rounded-full bg-emerald-500/10 border border-emerald-500/30 text-emerald-400">
        PN ✓
      </span>
    );
  if (upper === "INFERRED")
    return (
      <span className="px-2 py-0.5 text-xs rounded-full bg-blue-500/10 border border-blue-500/30 text-blue-400">
        PN ~
      </span>
    );
  return (
    <span className="px-2 py-0.5 text-xs rounded-full bg-red-500/10 border border-red-500/30 text-red-400">
      PN ✗
    </span>
  );
}

const PAGE_SIZE = 20;

export default function HistoryPage() {
  const [entries, setEntries] = useState<HistoryEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filterCls, setFilterCls] = useState("ALL");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [deleting, setDeleting] = useState<number | null>(null);

  const fetchData = useCallback(() => {
    setLoading(true);
    getHistory(200)
      .then((data) => {
        setEntries(data.history);
        setLoading(false);
      })
      .catch((err) => {
        setError(err.message);
        setLoading(false);
      });
  }, []);

  useEffect(() => { fetchData(); }, [fetchData]);

  const filtered = entries.filter((e) => {
    if (filterCls !== "ALL" && e.classification !== filterCls) return false;
    if (search) {
      const q = search.toLowerCase();
      const match =
        (e.filename || "").toLowerCase().includes(q) ||
        (e.txn_id || "").toLowerCase().includes(q) ||
        (e.classification || "").toLowerCase().includes(q);
      if (!match) return false;
    }
    return true;
  });

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const paginated = filtered.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);

  const successCount = entries.filter(
    (e) =>
      e.classification?.toUpperCase().includes("SUCCESS") ||
      e.classification?.toUpperCase().includes("NORMAL_USER")
  ).length;
  const failCount = entries.length - successCount;

  const handleDelete = async (id: number) => {
    if (!confirm(`Are you sure you want to delete record #${id}?`)) return;
    setDeleting(id);
    try {
      await deleteHistory(id);
      setEntries((prev) => prev.filter((e) => e.id !== id));
    } catch {
      alert("Delete failed.");
    }
    setDeleting(null);
  };

  return (
    <div className="flex-1 overflow-y-auto">
    <main className="max-w-6xl mx-auto px-4 py-8">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold text-gray-100">
            📋 Analysis History
          </h1>
          <p className="text-gray-500 mt-1">
            All previously persisted analyses
          </p>
        </div>
        <Link
          href="/"
          className="px-4 py-2 bg-[var(--bg-secondary)] border border-gray-700 rounded-lg text-sm text-gray-300 hover:border-blue-500/50 hover:text-blue-400 transition-colors"
        >
          ← Home
        </Link>
      </div>

      {/* Stats Bar */}
      {!loading && !error && entries.length > 0 && (
        <div className="grid grid-cols-3 gap-4 mb-6">
          <div className="bg-[var(--bg-secondary)] border border-gray-700 rounded-xl p-4 text-center">
            <div className="text-2xl font-bold text-gray-100">
              {entries.length}
            </div>
            <div className="text-xs text-gray-500 mt-1">Total analyses</div>
          </div>
          <div className="bg-emerald-500/5 border border-emerald-500/20 rounded-xl p-4 text-center">
            <div className="text-2xl font-bold text-emerald-400">
              {successCount}
            </div>
            <div className="text-xs text-emerald-500/70 mt-1">Successful</div>
          </div>
          <div className="bg-red-500/5 border border-red-500/20 rounded-xl p-4 text-center">
            <div className="text-2xl font-bold text-red-400">{failCount}</div>
            <div className="text-xs text-red-500/70 mt-1">Failed / Other</div>
          </div>
        </div>
      )}

      {/* Filter Panel */}
      {!loading && !error && entries.length > 0 && (
        <div className="flex flex-wrap items-center gap-3 mb-4 bg-[var(--bg-secondary)] border border-gray-700 rounded-xl px-4 py-3">
          <select
            value={filterCls}
            onChange={(e) => { setFilterCls(e.target.value); setPage(1); }}
            className="bg-[var(--bg-card)] border border-gray-600 rounded-lg px-3 py-1.5 text-sm text-gray-200 focus:outline-none focus:border-blue-500"
          >
            {CLASSIFICATIONS.map((c) => (
              <option key={c} value={c}>{c === "ALL" ? "All classifications" : c}</option>
            ))}
          </select>
          <input
            type="text"
            placeholder="Search by file, txnId, or class…"
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1); }}
            className="flex-1 min-w-[200px] bg-[var(--bg-card)] border border-gray-600 rounded-lg px-3 py-1.5 text-sm text-gray-200 placeholder-gray-500 focus:outline-none focus:border-blue-500"
          />
          <span className="text-xs text-gray-500">{filtered.length} results</span>
        </div>
      )}

      {/* Loading */}
      {loading && (
        <div className="text-center py-20">
          <div className="inline-block w-8 h-8 border-2 border-blue-500 border-t-transparent rounded-full animate-spin" />
          <p className="text-gray-500 mt-4">Loading history…</p>
        </div>
      )}

      {/* Error */}
      {error && (
        <div className="bg-red-500/10 border border-red-500/30 rounded-lg p-4 text-center">
          <p className="text-red-400">
            Failed to load history: {error}
          </p>
          <p className="text-gray-500 text-sm mt-2">
            Make sure the backend is running on port 8000.
          </p>
        </div>
      )}

      {/* Empty State */}
      {!loading && !error && entries.length === 0 && (
        <div className="text-center py-20 bg-[var(--bg-secondary)] rounded-xl border border-gray-700">
          <div className="text-5xl mb-4">📭</div>
          <h3 className="text-lg font-semibold text-gray-300">
            No analysis records yet
          </h3>
          <p className="text-gray-500 mt-2">
            Run your first analysis to start populating history.
          </p>
          <Link
            href="/"
            className="inline-block mt-4 px-5 py-2 bg-blue-600 hover:bg-blue-500 text-white rounded-lg text-sm transition-colors"
          >
            Run analysis →
          </Link>
        </div>
      )}

      {/* History Table */}
      {!loading && !error && filtered.length > 0 && (
        <div className="bg-[var(--bg-secondary)] rounded-xl border border-gray-700 overflow-hidden">
          {/* Table Header */}
          <div className="grid grid-cols-12 gap-2 px-4 py-3 bg-[var(--bg-card)] border-b border-gray-700 text-xs font-semibold text-gray-500 uppercase tracking-wider">
            <div className="col-span-1">#</div>
            <div className="col-span-2">Date</div>
            <div className="col-span-2">txnId</div>
            <div className="col-span-2">File</div>
            <div className="col-span-2">Classification</div>
            <div className="col-span-1">PN</div>
            <div className="col-span-1">Event</div>
            <div className="col-span-1"></div>
          </div>

          {/* Table Rows */}
          <div className="divide-y divide-gray-700/50">
            {paginated.map((entry) => (
              <div
                key={entry.id}
                className="grid grid-cols-12 gap-2 px-4 py-3 hover:bg-[var(--bg-card)]/50 transition-colors items-center group"
              >
                {/* ID */}
                <div className="col-span-1">
                  <Link href={`/analysis/${entry.id}`} className="text-blue-400 hover:text-blue-300 text-sm font-mono hover:underline">
                    #{entry.id}
                  </Link>
                </div>

                {/* Date */}
                <div className="col-span-2 text-sm text-gray-400">
                  {entry.created_at
                    ? new Date(entry.created_at + "Z").toLocaleString("en-US", {
                        day: "2-digit",
                        month: "2-digit",
                        year: "numeric",
                        hour: "2-digit",
                        minute: "2-digit",
                      })
                    : "—"}
                </div>

                {/* txnId */}
                <div className="col-span-2 font-mono text-sm text-cyan-400 truncate">
                  {entry.txn_id || "—"}
                </div>

                {/* Filename */}
                <div className="col-span-2 text-sm text-gray-400 truncate">
                  {entry.filename
                    ? entry.filename.replace("_ApplicationLogs.txt", "").replace("_AndroidAppLogs.txt", "")
                    : "—"}
                </div>

                {/* Classification */}
                <div className="col-span-2">
                  {entry.classification ? (
                    <span
                      className={`inline-block px-2 py-0.5 text-xs font-semibold rounded-md border ${classificationBg(entry.classification)} ${classificationColor(entry.classification)}`}
                    >
                      {entry.classification}
                    </span>
                  ) : (
                    <span className="text-gray-600 text-sm">—</span>
                  )}
                </div>

                {/* PN Status */}
                <div className="col-span-1">{pnBadge(entry.pn_status)}</div>

                {/* Event Count */}
                <div className="col-span-1 text-sm text-gray-400 font-mono">
                  {entry.event_count || 0}
                </div>

                {/* Delete */}
                <div className="col-span-1 flex justify-end">
                  <button
                    onClick={() => handleDelete(entry.id)}
                    disabled={deleting === entry.id}
                    className="opacity-0 group-hover:opacity-100 transition-opacity px-2 py-1 text-xs text-red-400 hover:bg-red-500/10 rounded"
                    title="Delete"
                  >
                    {deleting === entry.id ? "..." : "🗑"}
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Pagination */}
      {!loading && !error && totalPages > 1 && (
        <div className="flex items-center justify-center gap-2 mt-4">
          <button
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            disabled={page === 1}
            className="px-3 py-1.5 text-sm bg-[var(--bg-secondary)] border border-gray-700 rounded-lg text-gray-300 disabled:opacity-30 hover:border-blue-500/50 transition-colors"
          >
            ← Previous
          </button>
          <span className="text-sm text-gray-400">
            {page} / {totalPages}
          </span>
          <button
            onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
            disabled={page === totalPages}
            className="px-3 py-1.5 text-sm bg-[var(--bg-secondary)] border border-gray-700 rounded-lg text-gray-300 disabled:opacity-30 hover:border-blue-500/50 transition-colors"
          >
            Next →
          </button>
        </div>
      )}

      {/* Summary Note */}
      {!loading && !error && entries.length > 0 && (
        <div className="mt-4 text-center text-xs text-gray-600">
          Showing {filtered.length} / {entries.length} analysis records • persisted in PostgreSQL
        </div>
      )}
    </main>
    </div>
  );
}

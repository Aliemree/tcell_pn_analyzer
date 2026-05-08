"use client";

import { useEffect, useState } from "react";
import { HistoryEntry, getHistory } from "@/lib/api";
import Link from "next/link";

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

export default function HistoryPage() {
  const [entries, setEntries] = useState<HistoryEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getHistory(50)
      .then((data) => {
        setEntries(data.history);
        setLoading(false);
      })
      .catch((err) => {
        setError(err.message);
        setLoading(false);
      });
  }, []);

  const successCount = entries.filter(
    (e) =>
      e.classification?.toUpperCase().includes("SUCCESS") ||
      e.classification?.toUpperCase().includes("NORMAL_USER")
  ).length;
  const failCount = entries.length - successCount;

  return (
    <main className="max-w-6xl mx-auto px-4 py-8">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold text-gray-100">
            📋 Analiz Geçmişi
          </h1>
          <p className="text-gray-500 mt-1">
            Daha önce yapılan tüm analizlerin kayıtları
          </p>
        </div>
        <Link
          href="/"
          className="px-4 py-2 bg-[var(--bg-secondary)] border border-gray-700 rounded-lg text-sm text-gray-300 hover:border-blue-500/50 hover:text-blue-400 transition-colors"
        >
          ← Ana Sayfa
        </Link>
      </div>

      {/* Stats Bar */}
      {!loading && !error && entries.length > 0 && (
        <div className="grid grid-cols-3 gap-4 mb-6">
          <div className="bg-[var(--bg-secondary)] border border-gray-700 rounded-xl p-4 text-center">
            <div className="text-2xl font-bold text-gray-100">
              {entries.length}
            </div>
            <div className="text-xs text-gray-500 mt-1">Toplam Analiz</div>
          </div>
          <div className="bg-emerald-500/5 border border-emerald-500/20 rounded-xl p-4 text-center">
            <div className="text-2xl font-bold text-emerald-400">
              {successCount}
            </div>
            <div className="text-xs text-emerald-500/70 mt-1">Başarılı</div>
          </div>
          <div className="bg-red-500/5 border border-red-500/20 rounded-xl p-4 text-center">
            <div className="text-2xl font-bold text-red-400">{failCount}</div>
            <div className="text-xs text-red-500/70 mt-1">Hatalı / Diğer</div>
          </div>
        </div>
      )}

      {/* Loading */}
      {loading && (
        <div className="text-center py-20">
          <div className="inline-block w-8 h-8 border-2 border-blue-500 border-t-transparent rounded-full animate-spin" />
          <p className="text-gray-500 mt-4">Geçmiş yükleniyor...</p>
        </div>
      )}

      {/* Error */}
      {error && (
        <div className="bg-red-500/10 border border-red-500/30 rounded-lg p-4 text-center">
          <p className="text-red-400">
            Geçmiş yüklenemedi: {error}
          </p>
          <p className="text-gray-500 text-sm mt-2">
            Backend servisinin çalıştığından emin olun (port 8000).
          </p>
        </div>
      )}

      {/* Empty State */}
      {!loading && !error && entries.length === 0 && (
        <div className="text-center py-20 bg-[var(--bg-secondary)] rounded-xl border border-gray-700">
          <div className="text-5xl mb-4">📭</div>
          <h3 className="text-lg font-semibold text-gray-300">
            Henüz analiz kaydı yok
          </h3>
          <p className="text-gray-500 mt-2">
            İlk analizinizi yaparak geçmişi oluşturmaya başlayın.
          </p>
          <Link
            href="/"
            className="inline-block mt-4 px-5 py-2 bg-blue-600 hover:bg-blue-500 text-white rounded-lg text-sm transition-colors"
          >
            Analiz Yap →
          </Link>
        </div>
      )}

      {/* History Table */}
      {!loading && !error && entries.length > 0 && (
        <div className="bg-[var(--bg-secondary)] rounded-xl border border-gray-700 overflow-hidden">
          {/* Table Header */}
          <div className="grid grid-cols-12 gap-2 px-4 py-3 bg-[var(--bg-card)] border-b border-gray-700 text-xs font-semibold text-gray-500 uppercase tracking-wider">
            <div className="col-span-1">#</div>
            <div className="col-span-2">Tarih</div>
            <div className="col-span-2">txnId</div>
            <div className="col-span-2">Dosya</div>
            <div className="col-span-2">Sınıflandırma</div>
            <div className="col-span-1">PN</div>
            <div className="col-span-1">Event</div>
            <div className="col-span-1">Mod</div>
          </div>

          {/* Table Rows */}
          <div className="divide-y divide-gray-700/50">
            {entries.map((entry) => (
              <div
                key={entry.id}
                className="grid grid-cols-12 gap-2 px-4 py-3 hover:bg-[var(--bg-card)]/50 transition-colors items-center"
              >
                {/* ID */}
                <div className="col-span-1 text-gray-600 text-sm font-mono">
                  {entry.id}
                </div>

                {/* Date */}
                <div className="col-span-2 text-sm text-gray-400">
                  {entry.created_at
                    ? new Date(entry.created_at + "Z").toLocaleString("tr-TR", {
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

                {/* Mode */}
                <div className="col-span-1">
                  <span className="px-2 py-0.5 text-xs rounded-full bg-blue-500/10 border border-blue-500/20 text-blue-400">
                    {entry.mode}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Summary Note */}
      {!loading && !error && entries.length > 0 && (
        <div className="mt-4 text-center text-xs text-gray-600">
          Son {entries.length} analiz kaydı gösteriliyor • SQLite (WAL modu) ile
          kalıcı depolama
        </div>
      )}
    </main>
  );
}

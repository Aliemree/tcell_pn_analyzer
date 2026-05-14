"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import ClassificationBadge from "@/components/ClassificationBadge";
import PnStatusBadge from "@/components/PnStatusBadge";
import ConfidenceMeter from "@/components/ConfidenceMeter";
import CallTimeline from "@/components/CallTimeline";
import { AnalysisResult, getReport } from "@/lib/api";

interface HistoryDetail {
  id: number;
  created_at: string;
  txn_id?: string | null;
  filename?: string | null;
  mode: string;
  classification?: string | null;
  pn_status?: string | null;
  call_id?: string | null;
  event_count: number;
  summary?: string | null;
  result_json?: string | null;
}

type Tab = "summary" | "timeline" | "rootcause" | "technical" | "actions" | "report" | "raw";

const TABS: { key: Tab; label: string; icon: string }[] = [
  { key: "summary", label: "Özet", icon: "📋" },
  { key: "timeline", label: "Timeline", icon: "⏱" },
  { key: "rootcause", label: "Kök Neden", icon: "🔍" },
  { key: "technical", label: "Teknik Detay", icon: "⚙️" },
  { key: "actions", label: "Aksiyonlar", icon: "🎯" },
  { key: "report", label: "Rapor", icon: "📄" },
  { key: "raw", label: "Ham Veri", icon: "🗂" },
];

export default function AnalysisDetailPage() {
  const params = useParams();
  const id = Number(params.id);
  const [detail, setDetail] = useState<HistoryDetail | null>(null);
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<Tab>("summary");
  const [reportContent, setReportContent] = useState("");
  const [reportLoading, setReportLoading] = useState(false);

  useEffect(() => {
    if (!id) return;
    fetch(`/api/history/${id}`)
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json();
      })
      .then((data) => {
        setDetail(data);
        // Try parsing result_json
        if (data.result_json) {
          try {
            const parsed = JSON.parse(data.result_json);
            // Could be a single result or array
            if (Array.isArray(parsed) && parsed.length > 0) {
              setResult(parsed[0]);
            } else if (parsed.classification) {
              setResult(parsed);
            }
          } catch {
            // result_json might be in a different format
          }
        }
        setLoading(false);
      })
      .catch((err) => {
        setError(err.message);
        setLoading(false);
      });
  }, [id]);

  const loadReport = async (type: "executive" | "technical") => {
    setReportLoading(true);
    try {
      const data = await getReport(id, type);
      setReportContent(data.content || "Rapor bulunamadı.");
    } catch {
      setReportContent("Rapor yüklenemedi.");
    }
    setReportLoading(false);
  };

  if (loading) {
    return (
      <main className="max-w-5xl mx-auto px-4 py-10 text-center">
        <div className="inline-block w-8 h-8 border-2 border-blue-500 border-t-transparent rounded-full animate-spin" />
        <p className="text-gray-500 mt-4">Analiz yükleniyor...</p>
      </main>
    );
  }

  if (error || !detail) {
    return (
      <main className="max-w-5xl mx-auto px-4 py-10">
        <div className="bg-red-500/10 border border-red-500/30 rounded-xl p-6 text-center">
          <p className="text-red-400 text-lg mb-2">Analiz bulunamadı</p>
          <p className="text-gray-500 text-sm">{error || `ID #${id} için kayıt mevcut değil.`}</p>
          <Link href="/history" className="inline-block mt-4 px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white rounded-lg text-sm">
            ← Geçmişe Dön
          </Link>
        </div>
      </main>
    );
  }

  return (
    <main className="max-w-5xl mx-auto px-4 py-8">
      {/* Header */}
      <div className="flex items-start justify-between gap-4 mb-6">
        <div>
          <div className="flex items-center gap-3 mb-2">
            <Link href="/history" className="text-gray-500 hover:text-gray-300 text-sm">← Geçmiş</Link>
            <span className="text-gray-700">/</span>
            <span className="text-gray-400 text-sm font-mono">#{detail.id}</span>
          </div>
          <h1 className="text-2xl font-bold text-gray-100">Analiz Detayı</h1>
          <p className="text-gray-500 text-sm mt-1">
            {detail.filename || "Dosya adı bilinmiyor"} • {detail.mode} modu
          </p>
        </div>
        <div className="flex flex-col items-end gap-2">
          {detail.classification && <ClassificationBadge classification={detail.classification} />}
          <span className="text-xs text-gray-500">
            {detail.created_at ? new Date(detail.created_at + "Z").toLocaleString("tr-TR") : "—"}
          </span>
        </div>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-3 mb-6">
        <InfoCard label="Sınıflandırma" value={detail.classification || "—"} color={getClsColor(detail.classification)} />
        <InfoCard label="PN Status" value={detail.pn_status || "—"} color={getPnColor(detail.pn_status)} />
        <InfoCard label="Event Sayısı" value={String(detail.event_count || 0)} color="blue" />
        <InfoCard label="Mod" value={detail.mode.toUpperCase()} color="gray" />
        <InfoCard label="TxnID" value={detail.txn_id || "—"} color="cyan" mono />
      </div>

      {/* B/A Client & Call Info */}
      {result && (result.caller_msisdn || result.callee_msisdn || result.room_name || result.call_duration_sec) && (
        <div className="grid grid-cols-2 md:grid-cols-3 gap-3 mb-6">
          {result.caller_msisdn && (
            <div className="bg-blue-500/5 border border-blue-500/20 rounded-lg p-3">
              <div className="text-[10px] uppercase tracking-wider text-blue-400/70 mb-1">B Client (Log Sahibi)</div>
              <span className="text-sm font-mono font-bold text-blue-300">{result.caller_msisdn}</span>
            </div>
          )}
          {result.callee_msisdn && (
            <div className="bg-purple-500/5 border border-purple-500/20 rounded-lg p-3">
              <div className="text-[10px] uppercase tracking-wider text-purple-400/70 mb-1">A Client (Karşı Taraf)</div>
              <span className="text-sm font-mono font-bold text-purple-300">{result.callee_msisdn}</span>
            </div>
          )}
          {result.call_direction && (
            <div className="bg-emerald-500/5 border border-emerald-500/20 rounded-lg p-3">
              <div className="text-[10px] uppercase tracking-wider text-emerald-400/70 mb-1">Arama Yönü</div>
              <span className={`text-sm font-bold ${result.call_direction === "outgoing" ? "text-green-400" : "text-orange-400"}`}>
                {result.call_direction === "outgoing" ? "📤 Giden Arama" : "📥 Gelen Arama"}
              </span>
            </div>
          )}
          {result.call_duration_sec != null && result.call_duration_sec > 0 && (
            <div className="bg-yellow-500/5 border border-yellow-500/20 rounded-lg p-3">
              <div className="text-[10px] uppercase tracking-wider text-yellow-400/70 mb-1">Arama Süresi</div>
              <span className="text-lg font-black text-yellow-300">{result.call_duration_sec >= 60 ? `${Math.floor(result.call_duration_sec / 60)}dk ${Math.round(result.call_duration_sec % 60)}sn` : `${Math.round(result.call_duration_sec)}sn`}</span>
            </div>
          )}
          {result.call_resume_count > 0 && (
            <div className="bg-red-500/5 border border-red-500/20 rounded-lg p-3">
              <div className="text-[10px] uppercase tracking-wider text-red-400/70 mb-1">Uygulama Yeniden Aktif</div>
              <span className="text-sm font-bold text-red-300">🔄 {result.call_resume_count} kez</span>
            </div>
          )}
          {result.room_name && (
            <div className="col-span-2 md:col-span-3 bg-gray-500/5 border border-gray-600/30 rounded-lg p-3">
              <div className="text-[10px] uppercase tracking-wider text-gray-500 mb-1">Room Name</div>
              <span className="text-xs font-mono text-gray-300 break-all">{result.room_name}</span>
            </div>
          )}
        </div>
      )}

      {/* Confidence meter if available */}
      {result?.confidence && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-4 mb-6">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs uppercase tracking-wider text-gray-500 font-semibold">Güven Skoru</span>
            <span className="text-sm font-bold text-gray-300">{Math.round(result.confidence.total_score)}/100</span>
          </div>
          <ConfidenceMeter score={result.confidence.total_score} size="lg" />
          {result.confidence.explanation && (
            <p className="text-xs text-gray-500 mt-2">{result.confidence.explanation}</p>
          )}
        </div>
      )}

      {/* Tab Navigation */}
      <div className="flex gap-1 border-b border-gray-700 overflow-x-auto mb-6">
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
      <div className="min-h-[400px]">
        {activeTab === "summary" && <SummaryTab detail={detail} result={result} />}
        {activeTab === "timeline" && <TimelineTab result={result} />}
        {activeTab === "rootcause" && <RootCauseTab detail={detail} result={result} />}
        {activeTab === "technical" && <TechnicalTab detail={detail} result={result} />}
        {activeTab === "actions" && <ActionsTab result={result} detail={detail} />}
        {activeTab === "report" && <ReportTab id={id} content={reportContent} loading={reportLoading} onLoad={loadReport} />}
        {activeTab === "raw" && <RawTab detail={detail} result={result} />}
      </div>
    </main>
  );
}

// ── Tab Components ────────────────────────────────────────

function SummaryTab({ detail, result }: { detail: HistoryDetail; result: AnalysisResult | null }) {
  return (
    <div className="space-y-4">
      {detail.summary && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-6">
          <h3 className="text-xs uppercase tracking-wider text-gray-500 mb-2">Özet</h3>
          <p className="text-gray-200 text-lg leading-relaxed">{detail.summary}</p>
        </div>
      )}
      {result?.root_cause && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-6">
          <h3 className="text-xs uppercase tracking-wider text-gray-500 mb-2">Kök Neden</h3>
          <p className="text-gray-300">{result.root_cause}</p>
        </div>
      )}
      {result?.explanation && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-6">
          <h3 className="text-xs uppercase tracking-wider text-gray-500 mb-2">Detaylı Açıklama</h3>
          <p className="text-gray-300 text-sm leading-relaxed">{result.explanation}</p>
        </div>
      )}
      {result?.secondary_issues && result.secondary_issues.length > 0 && (
        <div className="bg-yellow-500/5 border border-yellow-500/20 rounded-xl p-6">
          <h3 className="text-xs uppercase tracking-wider text-yellow-500 mb-2">İkincil Sorunlar</h3>
          <ul className="space-y-1">
            {result.secondary_issues.map((issue, i) => (
              <li key={i} className="flex items-start gap-2 text-sm text-yellow-300">
                <span className="mt-0.5">⚠️</span><span>{issue}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
      {!detail.summary && !result?.root_cause && (
        <div className="text-center py-12 text-gray-500">
          <p className="text-4xl mb-3">📭</p>
          <p>Bu analiz için özet bilgisi bulunamadı.</p>
        </div>
      )}
    </div>
  );
}

function TimelineTab({ result }: { result: AnalysisResult | null }) {
  if (!result?.timeline || result.timeline.length === 0) {
    return <EmptyState icon="⏱" message="Timeline verisi bulunamadı." />;
  }
  return <CallTimeline timeline={result.timeline} />;
}

function RootCauseTab({ detail, result }: { detail: HistoryDetail; result: AnalysisResult | null }) {
  return (
    <div className="space-y-4">
      <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-6">
        <h3 className="text-sm font-semibold text-gray-300 mb-3">Birincil Sınıflandırma</h3>
        <div className="flex items-center gap-3 mb-3">
          <ClassificationBadge classification={detail.classification || "UNKNOWN_FAILURE"} />
          {detail.pn_status && <PnStatusBadge status={detail.pn_status} compact />}
        </div>
        <p className="text-gray-300">{result?.root_cause || detail.summary || "Kök neden bilgisi mevcut değil."}</p>
      </div>
      {result?.secondary_issues && result.secondary_issues.length > 0 && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-6">
          <h3 className="text-sm font-semibold text-gray-300 mb-3">İkincil Sorunlar</h3>
          <ul className="space-y-2">
            {result.secondary_issues.map((issue, i) => (
              <li key={i} className="flex items-start gap-2 text-sm text-yellow-400">
                <span className="mt-0.5">⚠️</span><span>{issue}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
      {/* Consistency info */}
      {result?.consistency && (
        <div className={`rounded-xl border p-6 ${result.consistency.is_consistent ? "bg-emerald-500/5 border-emerald-500/20" : "bg-red-500/5 border-red-500/20"}`}>
          <h3 className="text-sm font-semibold text-gray-300 mb-2">Tutarlılık Kontrolü</h3>
          <p className={`text-sm ${result.consistency.is_consistent ? "text-emerald-400" : "text-red-400"}`}>
            {result.consistency.is_consistent ? "✅ Sonuçlar tutarlı" : "⚠️ Tutarsızlık tespit edildi"}
          </p>
          {result.consistency.warnings?.map((w, i) => (
            <p key={i} className="text-xs text-gray-500 mt-1">• {w}</p>
          ))}
        </div>
      )}
    </div>
  );
}

function TechnicalTab({ detail, result }: { detail: HistoryDetail; result: AnalysisResult | null }) {
  if (!result) {
    return (
      <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-6">
        <h3 className="text-sm font-semibold text-gray-300 mb-3">Temel Bilgiler</h3>
        <div className="grid grid-cols-2 gap-3">
          <IdRow label="ID" value={String(detail.id)} />
          <IdRow label="TxnID" value={detail.txn_id || "—"} />
          <IdRow label="CallID" value={detail.call_id || "—"} />
          <IdRow label="Mode" value={detail.mode} />
          <IdRow label="Events" value={String(detail.event_count)} />
          <IdRow label="Filename" value={detail.filename || "—"} />
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-6">
        <h3 className="text-sm font-semibold text-gray-300 mb-4">State Durumları</h3>
        <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
          <StateCell label="PN" value={result.pn_status} />
          <StateCell label="Token" value={result.token_status} />
          <StateCell label="XMPP" value={result.xmpp_status} />
          <StateCell label="ICE" value={result.ice_status} />
          <StateCell label="Final" value={result.final_state} />
        </div>
      </div>
      <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-6">
        <h3 className="text-sm font-semibold text-gray-300 mb-3">Tanımlayıcılar</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
          <IdRow label="Call ID" value={result.call_id || "—"} />
          <IdRow label="Room Name" value={result.room_name || "—"} />
          <IdRow label="Platform" value={result.platform} />
          <IdRow label="Event Count" value={String(result.event_count)} />
          {result.call_duration_sec && <IdRow label="Duration" value={`${result.call_duration_sec.toFixed(1)}s`} />}
          {result.time_range && <IdRow label="Time Range" value={result.time_range} />}
        </div>
      </div>
      {/* Confidence breakdown */}
      {result.confidence && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-6">
          <h3 className="text-sm font-semibold text-gray-300 mb-3">Güven Skoru Detayı</h3>
          <div className="space-y-2">
            <ScoreRow label="Evidence" score={result.confidence.evidence_score} max={30} />
            <ScoreRow label="State Completeness" score={result.confidence.state_completeness_score} max={25} />
            <ScoreRow label="Consistency" score={result.confidence.consistency_score} max={20} />
            <ScoreRow label="Pattern Match" score={result.confidence.pattern_match_score} max={15} />
            <ScoreRow label="Context Coverage" score={result.confidence.context_coverage_score} max={10} />
          </div>
          {result.confidence.limiting_factors?.length > 0 && (
            <div className="mt-3 pt-3 border-t border-gray-700">
              <p className="text-xs text-gray-500 mb-1">Kısıtlayan Faktörler:</p>
              {result.confidence.limiting_factors.map((f, i) => (
                <p key={i} className="text-xs text-orange-400">• {f}</p>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function ActionsTab({ result, detail }: { result: AnalysisResult | null; detail: HistoryDetail }) {
  const actions = result?.action_items;
  if (!actions || actions.length === 0) {
    const defaultActions = getDefaultActions(detail.classification || "UNKNOWN_FAILURE");
    return (
      <div className="space-y-3">
        {defaultActions.map((action, i) => (
          <ActionCard key={i} action={action} />
        ))}
      </div>
    );
  }
  return (
    <div className="space-y-3">
      {actions.map((action, i) => (
        <ActionCard key={i} action={action} />
      ))}
    </div>
  );
}

function ReportTab({ id, content, loading, onLoad }: { id: number; content: string; loading: boolean; onLoad: (t: "executive" | "technical") => void }) {
  return (
    <div className="space-y-4">
      <div className="flex gap-3">
        <button onClick={() => onLoad("executive")} className="px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white rounded-lg text-sm font-medium transition-colors">
          📋 Yönetici Özeti
        </button>
        <button onClick={() => onLoad("technical")} className="px-4 py-2 bg-purple-600 hover:bg-purple-500 text-white rounded-lg text-sm font-medium transition-colors">
          ⚙️ Teknik Rapor
        </button>
        {content && (
          <button
            onClick={() => downloadMd(content, `report_${id}.md`)}
            className="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg text-sm font-medium transition-colors"
          >
            ⬇️ İndir (.md)
          </button>
        )}
      </div>
      {loading && <div className="text-gray-400 animate-pulse py-6">Rapor oluşturuluyor...</div>}
      {content && !loading && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-6 overflow-auto max-h-[600px]">
          <pre className="whitespace-pre-wrap text-sm text-gray-300 font-mono leading-relaxed">{content}</pre>
        </div>
      )}
      {!content && !loading && (
        <p className="text-gray-500 text-sm py-6">Yukarıdaki butonlardan rapor türü seçerek oluşturabilirsiniz.</p>
      )}
    </div>
  );
}

function RawTab({ detail, result }: { detail: HistoryDetail; result: AnalysisResult | null }) {
  const rawData = result || detail;
  return (
    <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-6 overflow-auto max-h-[600px]">
      <pre className="text-xs text-gray-400 font-mono whitespace-pre-wrap">
        {JSON.stringify(rawData, null, 2)}
      </pre>
    </div>
  );
}

// ── Helper Components ─────────────────────────────────────

function InfoCard({ label, value, color, mono }: { label: string; value: string; color: string; mono?: boolean }) {
  const colorMap: Record<string, string> = {
    red: "border-red-500/30 bg-red-500/10 text-red-400",
    green: "border-emerald-500/30 bg-emerald-500/10 text-emerald-400",
    blue: "border-blue-500/30 bg-blue-500/10 text-blue-400",
    yellow: "border-yellow-500/30 bg-yellow-500/10 text-yellow-400",
    cyan: "border-cyan-500/30 bg-cyan-500/10 text-cyan-400",
    gray: "border-gray-600 bg-gray-500/10 text-gray-400",
  };
  return (
    <div className={`rounded-lg border p-3 ${colorMap[color] || colorMap.gray}`}>
      <div className="text-[10px] uppercase tracking-wider opacity-70 mb-1">{label}</div>
      <div className={`text-sm font-bold truncate ${mono ? "font-mono text-xs" : ""}`}>{value}</div>
    </div>
  );
}

function StateCell({ label, value }: { label: string; value?: string | null }) {
  const v = value || "Unknown";
  const isGood = /CONNECTED|READY|RECEIVED|ESTABLISHED|SUCCESS/i.test(v);
  const isBad = /FAILED|MISSING|NOT_FOUND|ERROR|TIMEOUT|CRASH/i.test(v);
  const color = isGood ? "text-emerald-400 border-emerald-500/30 bg-emerald-500/10"
    : isBad ? "text-red-400 border-red-500/30 bg-red-500/10"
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
    <div className="flex items-center gap-2 text-sm">
      <span className="text-gray-500 min-w-[100px]">{label}:</span>
      <span className="font-mono text-blue-400 text-xs truncate">{value}</span>
    </div>
  );
}

function ScoreRow({ label, score, max }: { label: string; score: number; max: number }) {
  const pct = max > 0 ? (score / max) * 100 : 0;
  return (
    <div className="flex items-center gap-3">
      <span className="text-xs text-gray-500 w-36">{label}</span>
      <div className="flex-1 bg-gray-800 rounded-full h-1.5 overflow-hidden">
        <div className="h-full rounded-full bg-blue-500 transition-all" style={{ width: `${pct}%` }} />
      </div>
      <span className="text-xs text-gray-400 font-mono w-12 text-right">{score.toFixed(0)}/{max}</span>
    </div>
  );
}

function ActionCard({ action }: { action: { action_title: string; who_should_check: string; priority: string; explanation: string; concrete_next_step: string } }) {
  return (
    <div className="bg-[var(--bg-card)] rounded-xl border border-gray-700 p-5">
      <div className="flex items-center gap-3 mb-2">
        <span className={`px-2 py-0.5 rounded text-xs font-bold ${
          action.priority === "critical" ? "bg-red-500/20 text-red-400" :
          action.priority === "high" ? "bg-orange-500/20 text-orange-400" :
          action.priority === "medium" ? "bg-yellow-500/20 text-yellow-400" :
          "bg-blue-500/20 text-blue-400"
        }`}>
          {action.priority.toUpperCase()}
        </span>
        <span className="px-2 py-0.5 rounded text-xs bg-gray-700 text-gray-300">{action.who_should_check}</span>
      </div>
      <h4 className="text-gray-200 font-semibold mb-1">{action.action_title}</h4>
      {action.explanation && <p className="text-gray-400 text-sm mb-2">{action.explanation}</p>}
      {action.concrete_next_step && (
        <div className="text-sm text-blue-400 bg-blue-500/5 border border-blue-500/20 rounded-lg p-3">
          <span className="font-medium">Sonraki Adım:</span> {action.concrete_next_step}
        </div>
      )}
    </div>
  );
}

function EmptyState({ icon, message }: { icon: string; message: string }) {
  return (
    <div className="text-center py-12 text-gray-500">
      <p className="text-4xl mb-3">{icon}</p>
      <p>{message}</p>
    </div>
  );
}

// ── Helpers ───────────────────────────────────────────────

function getClsColor(cls: string | null | undefined): string {
  if (!cls) return "gray";
  const u = cls.toUpperCase();
  if (u.includes("SUCCESS") || u.includes("NORMAL")) return "green";
  if (u.includes("FAILURE") || u.includes("CRASH") || u.includes("ERROR")) return "red";
  if (u.includes("TOKEN") || u.includes("RACE") || u.includes("MISSED")) return "yellow";
  return "blue";
}

function getPnColor(pn: string | null | undefined): string {
  if (!pn) return "gray";
  const u = pn.toUpperCase();
  if (u === "RECEIVED") return "green";
  if (u === "INFERRED") return "blue";
  return "red";
}

function downloadMd(text: string, filename: string) {
  const blob = new Blob([text], { type: "text/markdown" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

function getDefaultActions(cls: string): { action_title: string; who_should_check: string; priority: string; explanation: string; concrete_next_step: string }[] {
  const map: Record<string, { action_title: string; who_should_check: string; priority: string; explanation: string; concrete_next_step: string }[]> = {
    PN_FAILURE: [
      { action_title: "FCM/APNs Token Kontrolü", who_should_check: "Backend Dev", priority: "critical", explanation: "PN cihaza ulaşmamış.", concrete_next_step: "Push token geçerliliğini ve delivery loglarını kontrol edin." },
      { action_title: "Cihaz Bağlantı Durumu", who_should_check: "Mobile Dev", priority: "high", explanation: "Cihaz ağ bağlantısı kontrol edilmeli.", concrete_next_step: "WiFi/LTE ve pil tasarrufu ayarlarını inceleyin." },
    ],
    XMPP_FAILURE: [
      { action_title: "XMPP Sunucu Kontrolü", who_should_check: "Backend Dev", priority: "critical", explanation: "XMPP bağlantısı kurulamadı.", concrete_next_step: "XMPP sunucu uptime ve TLS sertifikasını kontrol edin." },
    ],
    ICE_FAILURE: [
      { action_title: "TURN/STUN Kontrolü", who_should_check: "Backend Dev", priority: "critical", explanation: "ICE bağlantısı başarısız.", concrete_next_step: "TURN sunucu erişimini ve NAT tipini kontrol edin." },
    ],
    CALL_SUCCESS: [
      { action_title: "Sorun Yok", who_should_check: "Support", priority: "low", explanation: "Çağrı başarılı.", concrete_next_step: "Kullanıcıya çağrının başarılı tamamlandığını bildirin." },
    ],
  };
  return map[cls] || [
    { action_title: "Manuel İnceleme", who_should_check: "Mobile Dev", priority: "medium", explanation: "Otomatik analiz detayları yetersiz.", concrete_next_step: "Log dosyasını manuel inceleyin." },
  ];
}

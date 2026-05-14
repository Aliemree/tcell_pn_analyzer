"use client";

import { useState } from "react";
import { AnalysisResult, getReport } from "@/lib/api";
import ClassificationBadge from "./ClassificationBadge";
import SeverityBadge from "./SeverityBadge";
import PnStatusBadge from "./PnStatusBadge";
import CallTimeline from "./CallTimeline";

interface Props {
  result: AnalysisResult;
  historyId?: number | null;
}

type Tab = "summary" | "timeline" | "rootcause" | "technical" | "actions" | "report";

const TABS: { key: Tab; label: string; icon: string }[] = [
  { key: "summary", label: "Özet", icon: "📋" },
  { key: "timeline", label: "Timeline", icon: "⏱" },
  { key: "rootcause", label: "Kök Neden", icon: "🔍" },
  { key: "technical", label: "Teknik", icon: "⚙️" },
  { key: "actions", label: "Aksiyonlar", icon: "🎯" },
  { key: "report", label: "Rapor", icon: "📄" },
];

export default function ResultDetailTabs({ result, historyId }: Props) {
  const [activeTab, setActiveTab] = useState<Tab>("summary");
  const [reportContent, setReportContent] = useState<string>("");
  const [reportLoading, setReportLoading] = useState(false);

  const loadReport = async (type: "executive" | "technical") => {
    if (!historyId) return;
    setReportLoading(true);
    try {
      const data = await getReport(historyId, type);
      setReportContent(data.content || "Rapor bulunamadı.");
    } catch {
      setReportContent("Rapor yüklenemedi.");
    }
    setReportLoading(false);
  };

  return (
    <div className="space-y-4">
      {/* Summary Cards Bar */}
      <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-3">
        <MiniCard label="Classification" value={<ClassificationBadge classification={result.classification} />} />
        <MiniCard label="PN Status" value={<PnStatusBadge status={result.pn_status || "UNKNOWN"} />} />
        <MiniCard label="Platform" value={<span className="text-sm font-bold text-gray-200">{result.platform}</span>} />
        <MiniCard label="Events" value={<span className="text-lg font-black text-blue-400">{result.event_count}</span>} />
        {result.call_duration_sec && (
          <MiniCard label="Süre" value={<span className="text-lg font-black text-gray-200">{Math.round(result.call_duration_sec)}s</span>} />
        )}
        {result.call_direction && (
          <MiniCard label="Yön" value={<span className={`text-sm font-bold ${result.call_direction === "outgoing" ? "text-green-400" : "text-orange-400"}`}>{result.call_direction === "outgoing" ? "📤 Giden" : "📥 Gelen"}</span>} />
        )}
      </div>

      {/* B/A Client & Room Info */}
      {(result.caller_msisdn || result.callee_msisdn || result.room_name) && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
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
          {result.room_name && (
            <div className="bg-gray-500/5 border border-gray-600/30 rounded-lg p-3">
              <div className="text-[10px] uppercase tracking-wider text-gray-500 mb-1">Room Name</div>
              <span className="text-xs font-mono text-gray-300 break-all">{result.room_name}</span>
            </div>
          )}
          {result.call_direction && (
            <div className="bg-emerald-500/5 border border-emerald-500/20 rounded-lg p-3">
              <div className="text-[10px] uppercase tracking-wider text-emerald-400/70 mb-1">Arama Yönü</div>
              <span className="text-sm font-bold text-emerald-300">{result.call_direction === "outgoing" ? "📤 Giden Arama" : "📥 Gelen Arama"}</span>
            </div>
          )}
          {result.call_duration_sec != null && result.call_duration_sec > 0 && (
            <div className="bg-yellow-500/5 border border-yellow-500/20 rounded-lg p-3">
              <div className="text-[10px] uppercase tracking-wider text-yellow-400/70 mb-1">Arama Süresi</div>
              <span className="text-sm font-bold text-yellow-300">{result.call_duration_sec >= 60 ? `${Math.floor(result.call_duration_sec / 60)}dk ${Math.round(result.call_duration_sec % 60)}sn` : `${Math.round(result.call_duration_sec)}sn`}</span>
            </div>
          )}
          {result.call_resume_count > 0 && (
            <div className="bg-red-500/5 border border-red-500/20 rounded-lg p-3">
              <div className="text-[10px] uppercase tracking-wider text-red-400/70 mb-1">Uygulama Yeniden Aktif</div>
              <span className="text-sm font-bold text-red-300">🔄 {result.call_resume_count} kez</span>
            </div>
          )}
        </div>
      )}

      {/* Tab Navigation */}
      <div className="flex gap-1 border-b border-gray-700 overflow-x-auto pb-0">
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
      <div className="min-h-[300px]">
        {activeTab === "summary" && <SummaryTab result={result} />}
        {activeTab === "timeline" && <TimelineTab result={result} />}
        {activeTab === "rootcause" && <RootCauseTab result={result} />}
        {activeTab === "technical" && <TechnicalTab result={result} />}
        {activeTab === "actions" && <ActionsTab result={result} />}
        {activeTab === "report" && (
          <ReportTab
            result={result}
            historyId={historyId}
            content={reportContent}
            loading={reportLoading}
            onLoad={loadReport}
          />
        )}
      </div>
    </div>
  );
}

function MiniCard({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="bg-[var(--bg-secondary)] rounded-lg border border-gray-700 p-3">
      <div className="text-[10px] uppercase tracking-wider text-gray-500 mb-1">{label}</div>
      {value}
    </div>
  );
}

// ── Tab: Summary ──────────────────────────────────────────
function SummaryTab({ result }: { result: AnalysisResult }) {
  const cls = result.classification.replace(/_/g, " ").toLowerCase();
  return (
    <div className="space-y-6">
      <div className="bg-[var(--bg-secondary)] rounded-xl border border-gray-700 p-6 space-y-4">
        <div>
          <h3 className="text-xs uppercase tracking-wider text-gray-500 mb-1">Ne oldu?</h3>
          <p className="text-gray-200 text-lg">{result.root_cause || `Çağrı "${cls}" olarak sınıflandırıldı.`}</p>
        </div>
        <div>
          <h3 className="text-xs uppercase tracking-wider text-gray-500 mb-1">Kullanıcı ne yaşadı?</h3>
          <p className="text-gray-300">{getUserExperience(result.classification)}</p>
        </div>
        <div>
          <h3 className="text-xs uppercase tracking-wider text-gray-500 mb-1">Sorun nerede?</h3>
          <p className="text-gray-300">{getIssueLocation(result)}</p>
        </div>
      </div>
      {result.explanation && (
        <div className="bg-[var(--bg-secondary)] rounded-xl border border-gray-700 p-6">
          <h3 className="text-xs uppercase tracking-wider text-gray-500 mb-2">Detaylı Açıklama</h3>
          <p className="text-gray-300 text-sm leading-relaxed">{result.explanation}</p>
        </div>
      )}
    </div>
  );
}

// ── Tab: Timeline ─────────────────────────────────────────
function TimelineTab({ result }: { result: AnalysisResult }) {
  if (!result.timeline || result.timeline.length === 0) {
    return <div className="text-gray-500 text-center py-10">Timeline verisi bulunamadı.</div>;
  }
  return <CallTimeline timeline={result.timeline} />;
}

// ── Tab: Root Cause ───────────────────────────────────────
function RootCauseTab({ result }: { result: AnalysisResult }) {
  return (
    <div className="space-y-4">
      <div className="bg-[var(--bg-secondary)] rounded-xl border border-gray-700 p-6">
        <h3 className="text-sm font-semibold text-gray-300 mb-3">Birincil Kök Neden</h3>
        <div className="flex items-center gap-3 mb-3">
          <ClassificationBadge classification={result.classification} />
        </div>
        <p className="text-gray-300">{result.root_cause}</p>
      </div>

      {result.secondary_issues.length > 0 && (
        <div className="bg-[var(--bg-secondary)] rounded-xl border border-gray-700 p-6">
          <h3 className="text-sm font-semibold text-gray-300 mb-3">İkincil Sorunlar</h3>
          <ul className="space-y-2">
            {result.secondary_issues.map((issue, i) => (
              <li key={i} className="flex items-start gap-2 text-sm text-yellow-400">
                <span className="mt-0.5">⚠️</span>
                <span>{issue}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

// ── Tab: Technical ────────────────────────────────────────
function TechnicalTab({ result }: { result: AnalysisResult }) {
  return (
    <div className="space-y-4">
      {/* State Grid */}
      <div className="bg-[var(--bg-secondary)] rounded-xl border border-gray-700 p-6">
        <h3 className="text-sm font-semibold text-gray-300 mb-4">State Durumları</h3>
        <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
          <StateCell label="PN" value={result.pn_status} />
          <StateCell label="Token" value={result.token_status} />
          <StateCell label="XMPP" value={result.xmpp_status} />
          <StateCell label="ICE" value={result.ice_status} />
          <StateCell label="Final" value={result.final_state} />
        </div>
      </div>

      {/* Identifiers */}
      <div className="bg-[var(--bg-secondary)] rounded-xl border border-gray-700 p-6">
        <h3 className="text-sm font-semibold text-gray-300 mb-3">Tanımlayıcılar</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-2 text-sm">
          {result.call_id && <IdRow label="Call ID" value={result.call_id} />}
          {result.room_name && <IdRow label="Room Name" value={result.room_name} />}
          <IdRow label="Platform" value={result.platform} />
          <IdRow label="Event Count" value={String(result.event_count)} />
          {result.call_duration_sec && <IdRow label="Duration" value={`${result.call_duration_sec.toFixed(1)}s`} />}
        </div>
      </div>
    </div>
  );
}

// ── Tab: Actions ──────────────────────────────────────────
function ActionsTab({ result }: { result: AnalysisResult }) {
  const actions = getActionsForClassification(result.classification);
  return (
    <div className="space-y-3">
      {actions.map((action, i) => (
        <div key={i} className="bg-[var(--bg-secondary)] rounded-xl border border-gray-700 p-5">
          <div className="flex items-center gap-3 mb-2">
            <span className={`px-2 py-0.5 rounded text-xs font-bold ${
              action.priority === "critical" ? "bg-red-500/20 text-red-400" :
              action.priority === "high" ? "bg-orange-500/20 text-orange-400" :
              "bg-blue-500/20 text-blue-400"
            }`}>
              {action.priority.toUpperCase()}
            </span>
            <span className="px-2 py-0.5 rounded text-xs bg-gray-700 text-gray-300">
              {action.who}
            </span>
          </div>
          <h4 className="text-gray-200 font-semibold mb-1">{action.title}</h4>
          <p className="text-gray-400 text-sm mb-2">{action.explanation}</p>
          <div className="text-sm text-blue-400 bg-blue-500/5 border border-blue-500/20 rounded-lg p-3">
            <span className="font-medium">Sonraki Adım:</span> {action.step}
          </div>
        </div>
      ))}
    </div>
  );
}

// ── Tab: Report ───────────────────────────────────────────
function ReportTab({
  result,
  historyId,
  content,
  loading,
  onLoad,
}: {
  result: AnalysisResult;
  historyId?: number | null;
  content: string;
  loading: boolean;
  onLoad: (type: "executive" | "technical") => void;
}) {
  const downloadMd = (text: string, filename: string) => {
    const blob = new Blob([text], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-4">
      <div className="flex gap-3">
        <button
          onClick={() => onLoad("executive")}
          disabled={!historyId}
          className="px-4 py-2 bg-blue-600 hover:bg-blue-500 disabled:bg-gray-700 disabled:text-gray-500 text-white rounded-lg text-sm font-medium transition-colors"
        >
          📋 Yönetici Özeti
        </button>
        <button
          onClick={() => onLoad("technical")}
          disabled={!historyId}
          className="px-4 py-2 bg-purple-600 hover:bg-purple-500 disabled:bg-gray-700 disabled:text-gray-500 text-white rounded-lg text-sm font-medium transition-colors"
        >
          ⚙️ Teknik Rapor
        </button>
        {content && (
          <button
            onClick={() => downloadMd(content, `report_${historyId}.md`)}
            className="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg text-sm font-medium transition-colors"
          >
            ⬇️ İndir (.md)
          </button>
        )}
      </div>
      {!historyId && (
        <p className="text-gray-500 text-sm">Rapor oluşturmak için analiz geçmişe kaydedilmiş olmalıdır.</p>
      )}
      {loading && <div className="text-gray-400 animate-pulse">Rapor oluşturuluyor...</div>}
      {content && !loading && (
        <div className="bg-[var(--bg-secondary)] rounded-xl border border-gray-700 p-6">
          <pre className="whitespace-pre-wrap text-sm text-gray-300 font-mono leading-relaxed">{content}</pre>
        </div>
      )}
    </div>
  );
}

// ── Helpers ───────────────────────────────────────────────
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
    <div className="flex items-center gap-2">
      <span className="text-gray-500 min-w-[100px]">{label}:</span>
      <span className="font-mono text-blue-400 text-xs truncate">{value}</span>
    </div>
  );
}

function getUserExperience(cls: string): string {
  const map: Record<string, string> = {
    PN_FAILURE: "Kullanıcı gelen çağrı bildirimini hiç almadı.",
    RACE_CONDITION: "Bildirim geldi ama uygulama zamanında hazır olamadı.",
    TOKEN_DELAY: "Çağrı başlatma gecikti, kullanıcı bekledi.",
    XMPP_FAILURE: "Çağrı sinyali iletilemedi.",
    ICE_FAILURE: "Ses bağlantısı kurulamadı.",
    MEDIA_FAILURE: "Bağlantı kuruldu ama ses iletimi başarısız.",
    NETWORK_FAILURE: "Ağ problemi nedeniyle çağrı koptu.",
    CLIENT_CRASH: "Uygulama çöktü, çağrı kesildi.",
    GSM_CONFLICT: "GSM çağrısı VoIP çağrısını kesti.",
    CALL_SUCCESS: "Çağrı başarıyla tamamlandı.",
    CALL_MISSED: "Çağrı cevapsız kaldı.",
  };
  return map[cls] || "Çağrı tamamlanamadı.";
}

function getIssueLocation(result: AnalysisResult): string {
  const cls = result.classification;
  if (cls.includes("PN")) return "📡 Push Notification katmanı";
  if (cls.includes("TOKEN") || cls.includes("RACE")) return "🔑 Token/Auth katmanı";
  if (cls.includes("XMPP")) return "📨 XMPP sinyal katmanı";
  if (cls.includes("ICE") || cls.includes("MEDIA")) return "🔊 Media/WebRTC katmanı";
  if (cls.includes("NETWORK")) return "🌐 Ağ katmanı";
  if (cls.includes("CRASH")) return "💥 Uygulama (client)";
  if (cls.includes("SUCCESS")) return "✅ Sorun yok";
  return "❓ Belirlenemedi";
}

interface ActionTemplate {
  title: string;
  who: string;
  priority: string;
  explanation: string;
  step: string;
}

function getActionsForClassification(cls: string): ActionTemplate[] {
  const templates: Record<string, ActionTemplate[]> = {
    PN_FAILURE: [
      { title: "FCM/APNs Token Kontrolü", who: "Backend Dev", priority: "critical", explanation: "PN cihaza ulaşmamış.", step: "Push token geçerliliğini ve delivery loglarını kontrol edin." },
      { title: "Cihaz Bağlantı Durumu", who: "Mobile Dev", priority: "high", explanation: "Cihaz ağ bağlantısı kontrol edilmeli.", step: "WiFi/LTE ve pil tasarrufu ayarlarını inceleyin." },
    ],
    RACE_CONDITION: [
      { title: "Token Senkronizasyon", who: "Mobile Dev", priority: "critical", explanation: "PN geldiğinde token hazır değildi.", step: "VoipPnFetcher zamanlamasını ve fallback mekanizmasını kontrol edin." },
    ],
    XMPP_FAILURE: [
      { title: "XMPP Sunucu Kontrolü", who: "Backend Dev", priority: "critical", explanation: "XMPP bağlantısı kurulamadı.", step: "XMPP sunucu uptime ve TLS sertifikasını kontrol edin." },
    ],
    ICE_FAILURE: [
      { title: "TURN/STUN Kontrolü", who: "Backend Dev", priority: "critical", explanation: "ICE bağlantısı başarısız.", step: "TURN sunucu erişimini ve NAT tipini kontrol edin." },
    ],
    CALL_SUCCESS: [
      { title: "Sorun Yok", who: "Support", priority: "low", explanation: "Çağrı başarılı.", step: "Kullanıcıya çağrının başarılı tamamlandığını bildirin." },
    ],
  };
  return templates[cls] || [
    { title: "Manuel İnceleme", who: "Mobile Dev", priority: "medium", explanation: "Otomatik analiz yetersiz.", step: "Raw log dosyasını manuel inceleyin." },
  ];
}

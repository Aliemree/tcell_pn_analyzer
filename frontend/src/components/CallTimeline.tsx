import { TimelineEntry } from "@/lib/api";

interface CallTimelineProps {
  timeline: TimelineEntry[];
}

const EVENT_ICONS: Record<string, string> = {
  PN_RECEIVED: "📩",
  PN_DISPLAYED: "🔔",
  VOIP_PN: "📩",
  MISSED_CALL_PN: "📵",
  APP_WAKE: "📱",
  APP_LAUNCH: "🚀",
  WAKE_LOCK: "🔒",
  TOKEN_READY: "🔑",
  TOKEN_MISSING: "⚠️",
  XMPP_CONNECTING: "🔌",
  XMPP_CONNECTED: "✅",
  XMPP_PING: "💓",
  XMPP_ERROR: "❌",
  XMPP_TIMEOUT: "⏱️",
  ROOM_JOINED: "🏠",
  CALL_INITIATE: "📞",
  CALL_INCOMING: "📲",
  CALL_ACCEPT: "✅",
  RINGING: "🔔",
  CONFERENCE_WILL_JOIN: "🏠",
  CONFERENCE_JOINED: "🏠",
  OFFER_SENT: "📤",
  ANSWER_RECEIVED: "📥",
  OFFER_RECEIVED: "📥",
  OFFER_ANSWERED: "📤",
  ICE_CHECKING: "🔍",
  ICE_CONNECTED: "🔗",
  ICE_FAILED: "💔",
  DTLS_SUCCESS: "🔐",
  DTLS_FAILED: "💔",
  MEDIA_ESTABLISHED: "🎵",
  P2P_ESTABLISHED: "🔗",
  MEDIA_FLOWING: "🎵",
  CALL_ACTIVE: "📞",
  CALL_TERMINATED: "📴",
  CALL_FAILED: "❌",
  CALL_MISSED: "📵",
  CALL_ERROR: "❌",
  CALL_UNREACHABLE: "📵",
  CALL_ANSWERED: "✅",
  SETUP_TIME: "⏱️",
  ICE_TIMEOUT: "⏰",
  NETWORK_INFO: "📶",
  GSM_ACTIVE: "📶",
  TRANSPORT_EMPTY: "⚠️",
  JINGLE_TIMEOUT: "⏰",
  JS_CRASH: "💥",
  VOIP_PN_IOS: "📩",
  CALLKIT_INCOMING: "📲",
};

function formatDelta(ms: number | null): string {
  if (ms === null || ms === 0) return "T0";
  const sign = ms < 0 ? "-" : "+";
  const abs = Math.abs(ms);
  if (abs < 1000) return `T${sign}${abs}ms`;
  if (abs < 60000) return `T${sign}${(abs / 1000).toFixed(1)}s`;
  const min = Math.floor(abs / 60000);
  const sec = Math.floor((abs % 60000) / 1000);
  return `T${sign}${min}m${sec}s`;
}

export default function CallTimeline({ timeline }: CallTimelineProps) {
  if (!timeline.length) {
    return (
      <p className="text-gray-500 italic">No timeline events available.</p>
    );
  }

  return (
    <div className="relative">
      {/* Vertical line */}
      <div className="absolute left-6 top-2 bottom-2 w-0.5 bg-gray-600" />

      <div className="space-y-1">
        {timeline.map((entry, idx) => (
          <div key={idx} className="relative flex items-start gap-4 pl-2">
            {/* Node */}
            <div className="relative z-10 flex-shrink-0 w-10 h-10 rounded-full bg-[var(--bg-card)] border border-gray-600 flex items-center justify-center text-lg">
              {EVENT_ICONS[entry.event_type] ?? "•"}
            </div>

            {/* Content */}
            <div className="flex-1 min-w-0 py-1">
              <div className="flex items-center gap-3">
                <span className="text-xs font-mono text-blue-400">
                  {formatDelta(entry.delta_ms)}
                </span>
                <span className="text-xs font-mono text-gray-500">
                  {entry.timestamp}
                </span>
              </div>
              <p className="text-sm text-gray-200 mt-0.5">
                {entry.description}
              </p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

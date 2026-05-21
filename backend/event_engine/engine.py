"""
Event Engine – converts parsed log lines into structured VoIP events.

Tuned for Turkcell BiP VoIP logs (Android + iOS).
Each rule is a (compiled_regex, EventType, metadata_extractor) tuple.
Rules are applied to tag + " " + message for full context matching.
Only log-evidence-based events are emitted. No guessing.
"""

from __future__ import annotations

import re
from typing import Callable, Optional

from models.schemas import EventType, LogEvent
from parser.android_parser import ParsedLine


# ── Event Category Mapping ───────────────────────────────────
# Derived from EventType — used to group events logically.

EVENT_CATEGORY_MAP: dict[EventType, str] = {
    EventType.PN_RECEIVED: "PN",
    EventType.VOIP_PN: "PN",
    EventType.VOIP_PN_IOS: "PN",
    EventType.MISSED_CALL_PN: "PN",
    EventType.CALLKIT_INCOMING: "PN",
    EventType.TOKEN_READY: "TOKEN",
    EventType.TOKEN_MISSING: "TOKEN",
    EventType.WAKE_LOCK: "APP_LIFECYCLE",
    EventType.APP_LAUNCH: "APP_LIFECYCLE",
    EventType.APP_WAKE: "APP_LIFECYCLE",
    EventType.XMPP_CONNECTING: "XMPP",
    EventType.XMPP_CONNECTED: "XMPP",
    EventType.XMPP_ERROR: "XMPP",
    EventType.XMPP_TIMEOUT: "XMPP",
    EventType.CALL_INITIATE: "SIGNALING",
    EventType.CALL_INCOMING: "SIGNALING",
    EventType.CALL_ACCEPT: "SIGNALING",
    EventType.CALL_ANSWERED: "CALL_STATE",
    EventType.RINGING: "SIGNALING",
    EventType.CONFERENCE_WILL_JOIN: "SIGNALING",
    EventType.CONFERENCE_JOINED: "SIGNALING",
    EventType.ICE_CHECKING: "ICE",
    EventType.ICE_CONNECTED: "ICE",
    EventType.ICE_FAILED: "ICE",
    EventType.ICE_TIMEOUT: "ICE",
    EventType.DTLS_SUCCESS: "ICE",
    EventType.DTLS_FAILED: "ICE",
    EventType.P2P_ESTABLISHED: "MEDIA",
    EventType.MEDIA_ESTABLISHED: "MEDIA",
    EventType.OFFER_RECEIVED: "SIGNALING",
    EventType.ANSWER_RECEIVED: "SIGNALING",
    EventType.OFFER_SENT: "SIGNALING",
    EventType.OFFER_ANSWERED: "SIGNALING",
    EventType.CALL_TERMINATED: "CALL_STATE",
    EventType.CALL_MISSED: "CALL_STATE",
    EventType.CALL_ERROR: "CALL_STATE",
    EventType.JINGLE_TIMEOUT: "SIGNALING",
    EventType.JS_CRASH: "CRASH",
    EventType.NETWORK_INFO: "NETWORK",
    EventType.GSM_ACTIVE: "NETWORK",
    EventType.TRANSPORT_EMPTY: "NETWORK",
    EventType.CALL_ANALYTICS: "ANALYTICS",
    # iOS NSE
    EventType.NSE_PN_RECEIVED: "PN",
    EventType.NSE_XMPP_CONNECTED: "XMPP",
    EventType.NSE_XMPP_DISCONNECTED: "XMPP",
    EventType.NSE_COMPLETED: "PN",
    EventType.NSE_PN_DISPLAYED: "PN",
}


# ── Metadata extractors ─────────────────────────────────────

def _extract_meta(m: re.Match) -> dict:
    """Generic extractor that returns all named groups."""
    return {k: v for k, v in m.groupdict().items() if v is not None}


# ── Rule Definitions ────────────────────────────────────────
# Pattern is searched against tag + " " + message (full context).
# First matching rule wins per line.

PatternRule = tuple[re.Pattern, EventType, Optional[Callable[[re.Match], dict]]]

RULES: list[PatternRule] = [

    # ━━━━━━ ANDROID BiP RULES ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    # ── Push Notification (Android) ──
    (re.compile(r"BipFcmListenerService\s+FCM\s+onMessageReceived\s*->\s*pn\s+received\s+messageId\s*=\s*(?P<message_id>\S+)"),
     EventType.PN_RECEIVED, _extract_meta),

    (re.compile(r"BipFcmListenerService\s+FCM\s+onMessageReceived\s*->\s*incoming\s+call\s+voip\s+pn"),
     EventType.VOIP_PN, None),

    (re.compile(r"VoipPnFetcher\s+new\s+call\s+added\s+to\s+queue:\s*(?P<call_id>[a-f0-9\-]+)"),
     EventType.VOIP_PN, _extract_meta),

    (re.compile(r"VoipPnFetcher\s+processing\s+bg\s+incoming\s+call\s+with\s+callId:\s*(?P<call_id>[a-f0-9\-]+)"),
     EventType.VOIP_PN, _extract_meta),

    (re.compile(r"P2PCallManager\s+handleMissedCallNotification\s+callId:\s*(?P<call_id>[a-f0-9\-]+)"),
     EventType.MISSED_CALL_PN, _extract_meta),


    # VoipPnFetcher incoming call handled successfully (Android)
    (re.compile(r"VoipPnFetcher\s+incoming\s+call\s+handled\s+successfully\s+for\s+callId:\s*(?P<call_id>[a-f0-9\-]+)"),
     EventType.TOKEN_READY, _extract_meta),

    # ── Push Notification (iOS) ──
    (re.compile(r"NotificationActionHandler.*VoIP\s+to\s+Local\s+Notification"),
     EventType.PN_RECEIVED, None),

    (re.compile(r"Token\s+received\s*:\s*(?P<token>[a-f0-9]+),\s*pushRegistry"),
     EventType.TOKEN_READY, _extract_meta),

    # ── iOS VoIP Push (expanded) ──
    (re.compile(r"VoIP\s+Push\s+Received\s+pushRegistry"),
     EventType.VOIP_PN_IOS, None),

    (re.compile(r"didReceiveIncomingPush(?:With)?"),
     EventType.VOIP_PN_IOS, None),

    (re.compile(r"CallModule.*VoIP\s+PN.*Remote\s+notification\s+received"),
     EventType.VOIP_PN_IOS, None),

    (re.compile(r"appLaunchType\s+set\s+to\s+voipPush"),
     EventType.VOIP_PN_IOS, None),

    (re.compile(r"VOIP.*PayloadHandleBlock.*Push\s+Message\s+Type\s*:\s*(?P<pn_type>\w+)"),
     EventType.VOIP_PN_IOS, _extract_meta),

    # iOS VoIP PN payload JSON continuation line: "j": MSISDN = callee
    (re.compile(r'"j":\s*(?P<callee_msisdn>\d{10,12})\b'),
     EventType.VOIP_PN_IOS, _extract_meta),

    # ── CallKit Incoming Call (iOS) ──
    (re.compile(r"CallModule.*ReportNewIncomingCall.*(?:Caller|No\s+Error)"),
     EventType.CALLKIT_INCOMING, None),

    (re.compile(r"CallModule.*ReportNewIncomingCall.*KPI\s+\.callUIPresented"),
     EventType.CALLKIT_INCOMING, None),

    # ── Call Answered (iOS) ──
    (re.compile(r"CXAnswerCallAction\s+for\s+uuid:\s*(?P<uuid>[A-Z0-9\-]+)"),
     EventType.CALL_ANSWERED, _extract_meta),

    (re.compile(r"CallModule.*StateMachine.*Call\s+Event\s+Fired:\s*callAccepted"),
     EventType.CALL_ANSWERED, None),

    # ── Wake Lock / App Wake ──
    (re.compile(r"WakeLockManager\s+acquireWakeLock\s*=>\s*wakeLock\s+acquired"),
     EventType.WAKE_LOCK, None),

    (re.compile(r"CallSetupTimeHelper\s+setPNReceivedTime"),
     EventType.PN_RECEIVED, None),

    # ── App Launch (iOS) ──
    (re.compile(r"LaunchApp.*app\s+launched"),
     EventType.APP_LAUNCH, None),

    # ── Token (Android) ──
    (re.compile(r"VoipPnFetcher\s+Checking\s+incoming\s+call\s*-\s*hasToken:\s*true.*callId:\s*(?P<call_id>[a-f0-9\-]+).*roomName:\s*(?P<room_name>[^\s,]+)"),
     EventType.TOKEN_READY, _extract_meta),
    (re.compile(r"VoipPnFetcher\s+Checking\s+incoming\s+call\s*-\s*hasToken:\s*false.*callId:\s*(?P<call_id>[a-f0-9\-]+).*roomName:\s*(?P<room_name>[^\s,]+)"),
     EventType.TOKEN_MISSING, _extract_meta),

    (re.compile(r"P2PCallManager\s+Token\s+is\s+null\s+or\s+empty"),
     EventType.TOKEN_MISSING, None),

    (re.compile(r"P2PCallManager\s+tokenResponseTimer\s+expired"),
     EventType.TOKEN_MISSING, None),

    (re.compile(r"BipHealth:VoIP:CallErrorReasonExpired.*-\s*(?P<error_reason>\w+)"),
     EventType.CALL_ERROR, _extract_meta),

    # ── Token (iOS) ──
    (re.compile(r"CallModule.*Message.*Token\s+(request\s+)?message\s+(sent|received)"),
     EventType.TOKEN_READY, None),

    (re.compile(r"CallModule.*StateMachine.*waitingToken\s+to\s+tokenReceived"),
     EventType.TOKEN_READY, None),

    (re.compile(r"CallModule.*StateMachine.*waitingToken\s+to\s+ended"),
     EventType.TOKEN_MISSING, None),

    (re.compile(r"CallModule.*Configure.*Time\s+To\s+Media\s+Disabled.*No\s+token"),
     EventType.TOKEN_MISSING, None),

    # ── XMPP (Android) ──
    (re.compile(r"XmppConnectionManager\s+state\s+request\s+from\s+(?P<from_state>\w+)\s+to\s*->\s*(?P<to_state>\w+).*Calling\s+from\s*:\s*(?P<caller>.+)"),
     EventType.XMPP_CONNECTING, _extract_meta),

    (re.compile(r"TimsXMPPConnection\s+connectUsingConfiguration"),
     EventType.XMPP_CONNECTING, None),

    (re.compile(r"TimsXMPPConnection\s+Socket\s+connection\s+dns\s+type:\s*(?P<dns_type>\w+).*connecting\s+to\s+host"),
     EventType.XMPP_CONNECTING, _extract_meta),

    (re.compile(r"TimsXMPPConnection\s+Securing\s+plain\s+socket"),
     EventType.XMPP_CONNECTED, None),

    (re.compile(r"TimsXMPPConnection\s+Connecting.*failed"),
     EventType.XMPP_ERROR, None),

    (re.compile(r"XmppConnectionManager\s+(connectionClosed|connection\s*error|onDisconnected)"),
     EventType.XMPP_ERROR, None),

    (re.compile(r"XmppConnectionManager.*TimeoutException"),
     EventType.XMPP_TIMEOUT, None),

    (re.compile(r"DNSManager.*TimeoutException"),
     EventType.XMPP_TIMEOUT, None),

    # ── XMPP (iOS) ──
    (re.compile(r"CallModule.*XMPP.*XMPP\s+Connected"),
     EventType.XMPP_CONNECTED, None),

    (re.compile(r"CallModule.*XMPP.*Connection\s+Controlling\s+Is\s+Started"),
     EventType.XMPP_CONNECTING, None),

    # ── Call Initiate (Android) ──
    (re.compile(r"P2PCallManager\s+handleInitiate.*from:\s*(?P<from_jid>[^\s,]+).*roomName:\s*(?P<room_name>[^\s,]+).*callId:\s*(?P<call_id>[a-f0-9\-]+).*callType:\s*(?P<call_type>\w+)"),
     EventType.CALL_INITIATE, _extract_meta),

    # ── Call Initiate (iOS) ──
    (re.compile(r"CallModule.*Start\s+Call.*Voice\s+Call\s+Is\s+Starting"),
     EventType.CALL_INITIATE, None),

    (re.compile(r"CallModule.*Message.*Initiate\s+message\s+sent\s+to:\s*(?P<to_jid>\S+)"),
     EventType.CALL_INITIATE, _extract_meta),

    # ── Incoming Call (Android) ──
    (re.compile(r"P2PCallManager\s+setCallState\s+as\s+INCOMING"),
     EventType.CALL_INCOMING, None),

    (re.compile(r"P2PIncCallManagerImpl\s+showIncomingCallNotification"),
     EventType.CALL_INCOMING, None),

    # ── Accept (Android) ──
    (re.compile(r"P2PCallManager\s+acceptCall"),
     EventType.CALL_ACCEPT, None),

    (re.compile(r"P2PCallManager\s+setCallState\s+as\s+ACCEPT"),
     EventType.CALL_ACCEPT, None),

    # ── Ringing ──
    (re.compile(r"P2PCallApiImpl\s+sendInfoMessage.*state:\s*RINGING.*roomName:\s*(?P<room_name>[^\s,]+)"),
     EventType.RINGING, _extract_meta),

    (re.compile(r"P2PCallManager\s+ringingTimer\s+Started"),
     EventType.RINGING, None),

    (re.compile(r"CallModule.*StateMachine.*to\s+ringing\s+due\s+to\s+event\s+ringing"),
     EventType.RINGING, None),

    (re.compile(r"Info\s+message.*state:\s*ringing"),
     EventType.RINGING, None),

    # ── Conference / Room ──
    (re.compile(r"conferenceWillJoin"),
     EventType.CONFERENCE_WILL_JOIN, None),

    (re.compile(r"P2PCallManager\s+handleConferenceJoined"),
     EventType.CONFERENCE_JOINED, None),

    (re.compile(r"CallModule.*Jitsi-SDK.*conferenceJoined\s+received"),
     EventType.CONFERENCE_JOINED, None),

    (re.compile(r"CallModule.*StateMachine.*to\s+joined\s+for\s+callId:\s*(?P<call_id>[A-Za-z0-9\-]+)"),
     EventType.CONFERENCE_JOINED, _extract_meta),

    # iOS: CallModule Manager log — binds callId to roomName; primary room_name source
    (re.compile(r"CallModule.*Manager.*callId\s+is\s+(?P<call_id>[a-f0-9\-]{36}).*roomName\s+is\s+(?P<room_name>[\w\-]+_call)"),
     EventType.ROOM_JOINED, _extract_meta),

    # ── ICE / WebRTC ──
    (re.compile(r"oniceconnectionstatechange\s+checking"),
     EventType.ICE_CHECKING, None),

    (re.compile(r"CallSetupTimeHelper\s+startIceConnectionTime"),
     EventType.ICE_CHECKING, None),

    (re.compile(r"oniceconnectionstatechange\s+connected"),
     EventType.ICE_CONNECTED, None),

    (re.compile(r"reason\s*=\s*ice_connected|\"reason\"\s*:\s*\"ice_connected\""),
     EventType.ICE_CONNECTED, None),

    (re.compile(r"oniceconnectionstatechange\s+(failed|disconnected)"),
     EventType.ICE_FAILED, None),

    (re.compile(r"oniceconnectionstatechange\s+closed"),
     EventType.CALL_TERMINATED, None),

    (re.compile(r"IceCandidate.*srflx\s+candidate\s+took\s+too\s+long"),
     EventType.ICE_FAILED, None),

    # ── DTLS ──
    (re.compile(r"P2PCallManager\s+DTLS\s+handshake\s+is\s+successful"),
     EventType.DTLS_SUCCESS, None),

    (re.compile(r"P2PCallManager.*DTLS.*fingerprints.*invalid"),
     EventType.DTLS_FAILED, None),

    # ── P2P / Media Established ──
    (re.compile(r"Peer\s+to\s+peer\s+connection\s+established"),
     EventType.P2P_ESTABLISHED, None),

    (re.compile(r"P2PCallManager\s+handleMediaEstablished"),
     EventType.MEDIA_ESTABLISHED, None),

    (re.compile(r"CallModule.*StateMachine.*mediaEstablished\s+for\s+callId:\s*(?P<call_id>[A-Za-z0-9\-]+)"),
     EventType.MEDIA_ESTABLISHED, _extract_meta),

    (re.compile(r"CallModule.*StateMachine.*to\s+active\s+due\s+to\s+event\s+mediaEstablished"),
     EventType.MEDIA_ESTABLISHED, None),

    (re.compile(r"ICE\s+connected\s+and\s+mediaEstablishedOperations\s+started"),
     EventType.MEDIA_ESTABLISHED, None),

    # ── Signaling ──
    (re.compile(r"P2P\s+addIceCandidates"),
     EventType.OFFER_RECEIVED, None),

    (re.compile(r"createAnswer\s*\{|createAnswerOnSuccess"),
     EventType.ANSWER_RECEIVED, None),

    (re.compile(r"Will\s+start\s+P2P\s+with"),
     EventType.OFFER_SENT, None),

    (re.compile(r"Created\s+new\s+P2P\s+JingleSession"),
     EventType.OFFER_SENT, None),

    # ── Call Terminate (Android) ──
    (re.compile(r"P2PCallManager\s+handleTerminate\s+from.*roomName\s*:\s*(?P<room_name>[^\s,]+)\s*,\s*reason\s*:\s*(?P<reason>\w+)\s*,\s*callType\s*:\s*(?P<call_type>\w+)"),
     EventType.CALL_TERMINATED, _extract_meta),

    (re.compile(r"P2PCallManager\s+handleTerminateForMissedCall.*roomName\s*:\s*(?P<room_name>[^\s,]+)\s*,\s*reason\s*:\s*(?P<reason>\w+).*callId\s*:\s*(?P<call_id>[a-f0-9\-]+)"),
     EventType.CALL_MISSED, _extract_meta),

    (re.compile(r"P2PCallManager\s+setCallState\s+as\s+MISSED"),
     EventType.CALL_MISSED, None),

    (re.compile(r"P2PCallManager\s+endCall:\s*(?P<reason>\w+)"),
     EventType.CALL_ERROR, _extract_meta),

    (re.compile(r"P2PCallManager\s+handleCallError\s+(?P<error_detail>.+)"),
     EventType.CALL_ERROR, _extract_meta),

    (re.compile(r"P2PCallManager\s+setCallState\s+as\s+ERROR"),
     EventType.CALL_ERROR, None),

    (re.compile(r"P2PCallApiImpl\s+sendTerminateMessage.*roomName:\s*(?P<room_name>[^\s,]+).*reason:\s*(?P<reason>\w+).*subReason:\s*(?P<sub_reason>[^\s,]+)"),
     EventType.CALL_TERMINATED, _extract_meta),

    # ── Call Terminate (iOS) ──
    (re.compile(r"HANG_UP\s+event\s+received.*call\s+will\s+be\s+terminated"),
     EventType.CALL_TERMINATED, None),

    (re.compile(r"CallModule.*Jitsi-SDK.*runCallEvent\s+called\s+for\s+hangUp"),
     EventType.CALL_TERMINATED, None),

    (re.compile(r"CallModule.*StateMachine.*Call\s+State\s+Changed\s+from\s+(?P<from_state>\w+)\s+to\s+ended\s+for\s+callId:\s*(?P<call_id>[A-Za-z0-9\-]+)"),
     EventType.CALL_TERMINATED, _extract_meta),

    (re.compile(r"CallModule.*StateMachine.*to\s+sessionEnded\s+for\s+callId:\s*(?P<call_id>[A-Za-z0-9\-]+)"),
     EventType.CALL_TERMINATED, _extract_meta),

    (re.compile(r"CXEndCallAction\s+for\s+uuid:\s*(?P<uuid>[A-Z0-9\-]+)"),
     EventType.CALL_TERMINATED, _extract_meta),

    # ── Jingle IQ Timeout ──
    (re.compile(r"Jingle\s+IQ.*timeout|StropheErrorHandler.*reason.*timeout.*Jingle\s+IQ", re.IGNORECASE),
     EventType.JINGLE_TIMEOUT, None),

    (re.compile(r"StropheErrorHandler.*Strophe\s+error.*\"reason\"\s*:\s*\"timeout\".*\"operation\"\s*:\s*\"Jingle\s+IQ\""),
     EventType.JINGLE_TIMEOUT, None),

    # ── JS Engine Crash (Hermes) ──
    (re.compile(r"ReferenceError.*doesn't\s+exist.*js\s+engine:\s*hermes", re.IGNORECASE),
     EventType.JS_CRASH, None),

    (re.compile(r"FATAL\s+ERROR:\s*RCTFatalException.*ReferenceError"),
     EventType.JS_CRASH, None),

    (re.compile(r"Unhandled\s+JS\s+Exception.*ReferenceError"),
     EventType.JS_CRASH, None),

    (re.compile(r"TypeError.*Cannot\s+read\s+property.*of\s+undefined.*js\s+engine:\s*hermes", re.IGNORECASE),
     EventType.JS_CRASH, None),

    # ── ICE Timeout / Setup Time Exceeded ──
    (re.compile(r"Call\s+setup\s+time\s+is\s+above\s+threshold"),
     EventType.ICE_TIMEOUT, None),

    (re.compile(r"ICE\s+state\s+.*connecting.*(?:timeout|exceeded)", re.IGNORECASE),
     EventType.ICE_TIMEOUT, None),

    # ── iOS Call Initiate via XMPP message ──
    (re.compile(r"XMPPMessaging.*Message\s+with\s+ID:\s*\S+\s+received\s+and\s+messageType:\s*BIPMessageTypeConferenceP2PInitiate"),
     EventType.CALL_INITIATE, None),

    (re.compile(r"CallModule.*Message.*Initiate\s+Message\s+received\s+from:\s*(?P<from_jid>[^\s,]+)"),
     EventType.CALL_INITIATE, _extract_meta),

    # ── iOS XMPP Connection lifecycle ──
    (re.compile(r"xmppStreamDidAuthenticate|xmppStreamDidConnect"),
     EventType.XMPP_CONNECTED, None),

    (re.compile(r"Connection.*State\s+is\s+updated.*State:\s*Authenticated"),
     EventType.XMPP_CONNECTED, None),

    (re.compile(r"Connection.*xmppStreamWillConnect|Connection.*attemptToConnectIfRequired"),
     EventType.XMPP_CONNECTING, None),

    # ── iOS Token race detection ──
    (re.compile(r"CallModule.*Message.*There\s+is\s+no\s+token"),
     EventType.TOKEN_MISSING, None),

    (re.compile(r"CallModule.*StateMachine.*Call\s+Event\s+Fired:\s*updateToken"),
     EventType.TOKEN_READY, None),

    # ── iOS Ringing (expanded) ──
    (re.compile(r"CallModule.*StateMachine.*Call\s+State\s+Changed.*to\s+ringing"),
     EventType.RINGING, None),

    (re.compile(r"CallModule.*Message.*Info\s+message\s+sent.*state:\s*ringing"),
     EventType.RINGING, None),

    # ── P2P Jingle Session (SDP negotiation) ──
    (re.compile(r"JingleSessionPC.*Sending\s+session-accept"),
     EventType.OFFER_ANSWERED, None),

    (re.compile(r"setLocalDescriptionOnSuccess\s+type:\s*answer"),
     EventType.ANSWER_RECEIVED, None),

    (re.compile(r"setRemoteDescriptionOnSuccess.*have-remote-offer|Processing\s+the\s+MSIDs\s+for\s+MID"),
     EventType.OFFER_RECEIVED, None),

    # ── ICE state (Jitsi/WebRTC) ──
    (re.compile(r"P2P\s+PC\s+state\s+is\s+now\s+connecting.*ICE\s+state"),
     EventType.ICE_CHECKING, None),

    (re.compile(r"P2P\s+PC\s+state\s+is\s+now\s+connected.*ICE"),
     EventType.ICE_CONNECTED, None),


    # ── Call Analytics Summary (Android) ──
    (re.compile(r"CallAnalytics\s+handleGroupCall.*state=.*\$(?P<call_state>\w+)@.*name=(?P<room_name>[^\s,]+).*callEndReason=(?P<end_reason>\w+)"),
     EventType.CALL_TERMINATED, _extract_meta),

    (re.compile(r"CallHistoryManager\s+updateCallLog::call\s+direction:\s*(?P<direction>\d+).*call\s+status:\s*(?P<call_status>\w+).*callId:\s*(?P<call_id>[^\s,]+)"),
     EventType.CALL_TERMINATED, _extract_meta),

    # ── Network Info ──
    (re.compile(r"PushHelper\s+current\s+network:\s*Network\(type=(?P<network_type>[^)]+)"),
     EventType.NETWORK_INFO, _extract_meta),

    (re.compile(r"MessagingPresenter\s+onConnectionState:\s*(?P<network_type>\w+(?:\([^)]*\))?)"),
     EventType.NETWORK_INFO, _extract_meta),

    # VoIPSDK network info: [app:net-info] Network changed {"networkType":"cellular","cellularGeneration":"4g",...}
    (re.compile(r'VoIPSDK.*\[app:net-info\].*Network changed.*"networkType"\s*:\s*"(?P<network_type>[^"]+)"'),
     EventType.NETWORK_INFO, _extract_meta),

    # SmackAndroidBip connectivity change: noConnectivity: true/null + networkInfo state
    (re.compile(r'SmackAndroidBip\s+ConnectivityChange\s+noConnectivity:\s*(?P<no_connectivity>\w+).*networkType:\s*(?P<network_type_code>\d+).*state:\s*(?P<connection_state>[A-Z/]+)'),
     EventType.NETWORK_INFO, _extract_meta),

    # MessagingPresenter login success (indicates XMPP/messaging connection established)
    (re.compile(r"MessagingPresenter\s+onLoginSuccess"),
     EventType.XMPP_CONNECTED, None),

    # ── Jitsi SDK Init ──
    (re.compile(r"JitsiMeetActivity\s+WebRTC\s+logging\s+severity"),
     EventType.APP_WAKE, None),

    (re.compile(r"CallModule.*Jitsi-SDK.*WebRTCLogLevel"),
     EventType.APP_WAKE, None),

    # ── CallKit (iOS) ──
    (re.compile(r"CallModule.*CallKitProxy.*providerDidBegin"),
     EventType.APP_WAKE, None),

    # ── GSM conflict ──
    (re.compile(r"GsmCallStateHandler\s+setGsmCallState::gsmCallActive:\s*true"),
     EventType.GSM_ACTIVE, None),

    (re.compile(r"GsmCallStateHandler.*gsmCallRinging:\s*true"),
     EventType.GSM_ACTIVE, None),

    (re.compile(r"CallModule.*CallKitProxy.*gsmCallStateChanged"),
     EventType.GSM_ACTIVE, None),

    (re.compile(r"(?i)(audioSession|audio\s*route).*(interrupt|lost|phone)"),
     EventType.GSM_ACTIVE, None),

    # ── Transport Empty ──
    (re.compile(r"(?i)transport\s*(is\s*)?empty"),
     EventType.TRANSPORT_EMPTY, None),

    # ── Call Analytics Ground Truth (Android SDK) ──
    (re.compile(r"CallAnalytics\s+sendWithIncrement.*CallResult,\s*(?P<call_result>\w+).*CallEndReason,\s*(?P<end_reason>\w+)"),
     EventType.CALL_ANALYTICS, _extract_meta),

    (re.compile(r"CallAnalytics\s+handleGroupCall.*isMediaEstablished=(?P<media_established>true|false).*callInternalId=(?P<call_id>[a-f0-9\-]+)"),
     EventType.CALL_ANALYTICS, _extract_meta),

    # ── iOS willJoin → ended (media/ICE failure) ──
    (re.compile(r"CallModule.*StateMachine.*from\s+willJoin\s+to\s+ended"),
     EventType.CALL_ERROR, None),

    # ── Linphone / SIP (older format) ──
    (re.compile(r"Linphone.*Register.*failed.*io\s*error"),
     EventType.XMPP_ERROR, None),

    (re.compile(r"Linphone.*Registration.*failed"),
     EventType.XMPP_ERROR, None),

    # ━━━━━━ iOS NSE (Notification Service Extension) RULES ━━━━━━━━━━

    # NSE received a PN (typo "reseived" is in the actual BiP NSE source)
    (re.compile(r"\[NSE\]:\s+res[ée]ived\s+a\s+new\s+PN\s+with\s+identifier:\s*(?P<identifier>[A-Z0-9\-]+)"),
     EventType.NSE_PN_RECEIVED, _extract_meta),

    # NSE completed its lifecycle successfully
    (re.compile(r"\[NSE\]\s+completeNSE\s+token:\s*(?P<txn_id>\S+)"),
     EventType.NSE_COMPLETED, _extract_meta),

    # DelayedOperation: completeNSEOperation SUCCESS/FAILURE
    (re.compile(r"\[DelayedOperation\]:\s+completeNSEOperation\s+has\s+been\s+run\s+for\s+(?P<txn_id>\S+)\.\s+SUCCESS:\s+(?P<success>true|false)"),
     EventType.NSE_COMPLETED, _extract_meta),

    # NSE XMPP connected
    (re.compile(r"\[NSE\]\s+XMPP\.\s+connected"),
     EventType.NSE_XMPP_CONNECTED, None),

    # NSE XMPP disconnected (captures error string if present)
    (re.compile(r"\[NSE\]\s+xmppStreamDidDisconnect\s+with\s+error:\s*(?P<error>.+)"),
     EventType.NSE_XMPP_DISCONNECTED, _extract_meta),

    # KPI: notification displayed to user
    (re.compile(r"\[NotificationKPI\]\s+\[Storage\]:\s+KPI\s+status\s+has\s+been\s+added\s+id:\s*(?P<txn_id>\S+)\s+event:\s+Displayed"),
     EventType.NSE_PN_DISPLAYED, _extract_meta),
]


# ── callId / cid / roomName extraction (applied to every matched event) ──
_CALLID_PATTERNS = [
    re.compile(r"callId:\s*(?P<callid>[a-fA-F0-9\-]+(?:_[a-zA-Z0-9\-]+)*)"),
    re.compile(r"callId\s*=\s*(?P<callid>[a-fA-F0-9\-]+)"),
    re.compile(r"callInternalId=(?P<callid>[a-fA-F0-9\-]+)"),
    re.compile(r"for\s+callId:\s*(?P<callid>[A-Za-z0-9\-]+)"),
    re.compile(r"call_id\s*[=:]\s*\"?(?P<callid>[a-fA-F0-9\-]+)"),
]

_ROOMNAME_PATTERNS = [
    re.compile(r"roomName:\s*(?P<room>\d+_[a-fA-F0-9\-]+_call)"),
    re.compile(r"roomName\s*=\s*(?P<room>\d+_[a-fA-F0-9\-]+_call)"),
    re.compile(r"name=(?P<room>\d+_[a-fA-F0-9\-]+_call)"),
    re.compile(r"room_?[Nn]ame\s*[=:]\s*\"?(?P<room>[a-zA-Z0-9\-_]+)"),
    re.compile(r"the\s+roomName\s+is\s+(?P<room>\S+)"),
    re.compile(r"bipRoomName=(?P<room>\S+?)[,}]"),
]


def _extract_ids_from_line(msg: str) -> dict:
    """Extract callId/cid/room from any log line."""
    meta: dict = {}
    for pat in _CALLID_PATTERNS:
        m = pat.search(msg)
        if m:
            meta["call_id"] = m.group("callid")
            break
    for pat in _ROOMNAME_PATTERNS:
        m = pat.search(msg)
        if m:
            meta["room_name"] = m.group("room")
            break
    return meta


def extract_events(parsed_lines: list[ParsedLine]) -> list[LogEvent]:
    """
    Apply all rules to parsed log lines and emit VoIP events.
    Pattern is matched against tag + " " + message for full context.
    Each line can match at most ONE rule (first match wins) to avoid duplicates.
    """
    events: list[LogEvent] = []
    seen_timestamps: dict[str, set[str]] = {}  # event_type -> set of ts_keys

    for line in parsed_lines:
        # Combine tag and message for full matching context
        full_text = f"{line.tag} {line.message}"
        for pattern, event_type, extractor in RULES:
            m = pattern.search(full_text)
            if m:
                # Deduplicate: same event type within same second window
                ts_key = line.timestamp[:19]  # YYYY-MM-DD HH:mm:ss
                evt_key = event_type.value
                if evt_key not in seen_timestamps:
                    seen_timestamps[evt_key] = set()

                # Allow certain events to have duplicates (timing, termination)
                dedup_exempt = {
                    EventType.CALL_TERMINATED,
                    EventType.XMPP_CONNECTING, EventType.NETWORK_INFO,
                    EventType.CALL_MISSED,
                    EventType.CALL_INITIATE,  # XMPPMessaging rule fires before from_jid rule in same second
                }
                if event_type not in dedup_exempt:
                    if ts_key in seen_timestamps[evt_key]:
                        break
                    seen_timestamps[evt_key].add(ts_key)

                metadata = extractor(m) if extractor else {}
                metadata["tag"] = line.tag

                # Always try to extract callId/room from the raw line
                ids = _extract_ids_from_line(line.raw)
                for k, v in ids.items():
                    if k not in metadata or not metadata[k]:
                        metadata[k] = v

                events.append(LogEvent(
                    timestamp=line.timestamp,
                    event_type=event_type,
                    raw_line=line.raw,
                    metadata=metadata,
                    line_number=line.line_number if line.line_number else None,
                    source_file=line.source_file if line.source_file else None,
                    matched_pattern_name=pattern.pattern[:80],
                    event_category=EVENT_CATEGORY_MAP.get(event_type, "OTHER"),
                ))
                break  # first match wins

    return events


def extract_call_id_from_events(events: list[LogEvent]) -> Optional[str]:
    """Try to find call_id from event metadata."""
    for ev in events:
        cid = ev.metadata.get("call_id")
        if cid:
            return cid
    return None


def extract_room_name_from_events(events: list[LogEvent]) -> Optional[str]:
    """Try to find room_name from event metadata."""
    for ev in events:
        room = ev.metadata.get("room_name")
        if room:
            return room
    return None

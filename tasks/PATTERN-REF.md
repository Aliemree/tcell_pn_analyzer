# Pattern Genişletme Referans

> Event engine'e eklenecek yeni pattern'lar, kategori bazlı.
> ✅ = Gerçek veride doğrulandı ve engine.py'ye eklendi
> 🔲 = Gerçek veride görüldü, henüz eklenmedi
> ❌ = Gerçek veride bulunamadı, ekleme

---

## PN / Push Notification

```
# Mevcut (event_engine/engine.py'de var) ✅
BipFcmListenerService FCM onMessageReceived -> incoming call voip pn  ✅ (VOIP_PN)
VoipPnFetcher new call added to queue  ✅ (VOIP_PN)
VoipPnFetcher processing bg incoming call  ✅ (VOIP_PN)
P2PCallManager handleMissedCallNotification  ✅ (MISSED_CALL_PN)
VoIP Push Received pushRegistry  ✅ (VOIP_PN_IOS)
didReceiveIncomingPush  ✅ (VOIP_PN_IOS)
CallModule VoIP PN Remote notification received  ✅ (VOIP_PN_IOS)
appLaunchType set to voipPush  ✅ (VOIP_PN_IOS)
PayloadHandleBlock Push Message Type  ✅ (VOIP_PN_IOS)
ReportNewIncomingCall  ✅ (CALLKIT_INCOMING)
CallSetupTimeHelper setPNReceivedTime  ✅ (PN_RECEIVED)

# Eklenecek / Doğrulanacak
🔲 FirebaseMessaging (gerçek veride yok — BipFcmListenerService kullanılıyor)
❌ APNs.*received (iOS'ta direkt APNs logu yok, pushRegistry üzerinden geliyor)
```

---

## Call UI / CallKit

```
# Mevcut ✅
CallModule ReportNewIncomingCall  ✅ (CALLKIT_INCOMING)
CXAnswerCallAction  ✅ (CALL_ANSWERED)
CallModule StateMachine callAccepted  ✅ (CALL_ANSWERED)
CXEndCallAction  ✅ (CALL_TERMINATED) — YENİ EKLENDİ
P2PIncCallManagerImpl showIncomingCallNotification  ✅ (CALL_INCOMING)
CallModule CallKitProxy providerDidBegin  ✅ (APP_WAKE)
```

---

## Token

```
# Mevcut ✅
VoipPnFetcher Checking incoming call - hasToken:  ✅ (TOKEN_READY)
P2PCallManager Token is null or empty  ✅ (TOKEN_MISSING)
P2PCallManager tokenResponseTimer expired  ✅ (TOKEN_MISSING) — YENİ EKLENDİ
CallModule Message Token message sent/received  ✅ (TOKEN_READY)
CallModule StateMachine waitingToken to tokenReceived  ✅ (TOKEN_READY)
CallModule StateMachine waitingToken to ended  ✅ (TOKEN_MISSING) — YENİ EKLENDİ
CallModule Configure Time To Media Disabled No token  ✅ (TOKEN_MISSING) — YENİ EKLENDİ
CallModule Message There is no token  ✅ (TOKEN_MISSING)
CallModule StateMachine updateToken  ✅ (TOKEN_READY)
BipHealth:VoIP:CallErrorReasonExpired TokenResponseTimerExpired  ✅ (CALL_ERROR) — YENİ EKLENDİ
```

---

## XMPP

```
# Mevcut ✅
XmppConnectionManager state request  ✅ (XMPP_CONNECTING)
TimsXMPPConnection connectUsingConfiguration  ✅ (XMPP_CONNECTING)
TimsXMPPConnection Socket connection dns  ✅ (XMPP_CONNECTING)
TimsXMPPConnection Securing plain socket  ✅ (XMPP_CONNECTED)
TimsXMPPConnection Connecting failed  ✅ (XMPP_ERROR)
XmppConnectionManager connectionClosed/error/onDisconnected  ✅ (XMPP_ERROR)
XmppConnectionManager TimeoutException  ✅ (XMPP_TIMEOUT)
DNSManager TimeoutException  ✅ (XMPP_TIMEOUT)
xmppStreamDidAuthenticate/xmppStreamDidConnect  ✅ (XMPP_CONNECTED)
Connection State updated Authenticated  ✅ (XMPP_CONNECTED)
Connection xmppStreamWillConnect/attemptToConnectIfRequired  ✅ (XMPP_CONNECTING)
CallModule XMPP Connected  ✅ (XMPP_CONNECTED)

# Gerçek veride görülen ek XMPP pattern'lar (engine'de mevcut kapsamda):
🔲 XMPPReconnect: stop / teardownReconnectTimer / setupReconnectTimer
🔲 XMPPReconnect: attempt #N
🔲 XMPPBackgroundManager Did acquire XMPP by callSession
# Bunlar XMPP_CONNECTING'in detay logları — ek event olarak ekleme gereksiz
```

---

## Signaling

```
# Mevcut ✅
P2PCallManager handleInitiate  ✅ (CALL_INITIATE)
CallModule Start Call  ✅ (CALL_INITIATE)
CallModule Message Initiate message sent  ✅ (CALL_INITIATE)
P2PCallManager setCallState INCOMING  ✅ (CALL_INCOMING)
P2PCallManager acceptCall  ✅ (CALL_ACCEPT)
P2PCallApiImpl sendInfoMessage RINGING  ✅ (RINGING)
CallModule StateMachine to ringing  ✅ (RINGING)
conferenceWillJoin  ✅ (CONFERENCE_WILL_JOIN)
P2PCallManager handleConferenceJoined  ✅ (CONFERENCE_JOINED)
XMPPMessaging BIPMessageTypeConferenceP2PInitiate  ✅ (CALL_INITIATE)
JingleSessionPC Sending session-accept  ✅ (OFFER_ANSWERED)

# Gerçek veride doğrulanmış ek pattern'lar:
🔲 JingleSessionPC P2P PC state is now connecting (ICE state) — mevcut var ✅
🔲 P2PCallApiImpl sendTerminateMessage reason NORMAL/subReason  ✅ (CALL_TERMINATED)
🔲 CallModule StateMachine Call Event Fired: remoteJabberIDReceived
🔲 CallModule StateMachine Call Event Fired: remoteFeaturesReceived
# Son ikisi bilgilendirme amaçlı, kritik event değil
```

---

## ICE / WebRTC

```
# Mevcut ✅
oniceconnectionstatechange checking  ✅ (ICE_CHECKING)
CallSetupTimeHelper startIceConnectionTime  ✅ (ICE_CHECKING)
oniceconnectionstatechange connected  ✅ (ICE_CONNECTED)
oniceconnectionstatechange failed/disconnected  ✅ (ICE_FAILED)
oniceconnectionstatechange closed  ✅ (CALL_TERMINATED)
P2PCallManager DTLS handshake successful  ✅ (DTLS_SUCCESS)
P2PCallManager DTLS fingerprints invalid  ✅ (DTLS_FAILED)
Peer to peer connection established  ✅ (P2P_ESTABLISHED)
P2P PC state is now connecting (ICE state)  ✅ (ICE_CHECKING)
P2P PC state is now connected  ✅ (ICE_CONNECTED)
Jingle IQ timeout / StropheErrorHandler timeout  ✅ (JINGLE_TIMEOUT)
Call setup time is above threshold  ✅ (ICE_TIMEOUT)

# Gerçek veride doğrulanmış ek pattern'lar:
🔲 [WebrtcModule] ERROR - Failed to set stereo playout mode (iOS - bilgi, hata değil)
🔲 VoIPSDK [INFO] [rtc:TraceablePeerConnection] oniceconnectionstatechange (Android SDK format)
# İkincisi mevcut pattern'larla yakalanıyor (oniceconnectionstatechange match eder)
```

---

## Media

```
# Mevcut ✅
P2PCallManager handleMediaEstablished  ✅ (MEDIA_ESTABLISHED)
CallModule StateMachine mediaEstablished  ✅ (MEDIA_ESTABLISHED)
CallModule StateMachine to active due to event mediaEstablished  ✅ (MEDIA_ESTABLISHED)
ICE connected and mediaEstablishedOperations started  ✅ (MEDIA_ESTABLISHED)

# Gerçek veride doğrulanmış ek pattern'lar:
🔲 CallModule Audio Session configured (bilgi, kritik event değil)
🔲 CallModule Audio Session Preparing to play media established sound: false/true
# Bunlar bilgilendirme, MEDIA_ESTABLISHED zaten ayrı yakalanıyor
```

---

## Network

```
# Mevcut ✅
PushHelper current network: Network(type=  ✅ (NETWORK_INFO)
MessagingPresenter onConnectionState  ✅ (NETWORK_INFO)
transport empty  ✅ (TRANSPORT_EMPTY)

# Gerçek veride doğrulanmış network bilgileri:
# ConnectionType değerleri: WIFI, 4G, 5G, LTE, 3G
# CallAnalytics'te ConnectionType parametresi var
🔲 connection.pingThresholdExceeded (ErrorReason olarak geliyor, ayrı pattern gereksiz)
🔲 connection.localNetworkConnectionProblem (ErrorReason olarak geliyor)
🔲 connection.droppedError (ErrorReason olarak geliyor)
# Bu üçü BipHealth:VoIP:CallErrorReasonExpired pattern'ı ile yakalanıyor
```

---

## Crash / Exception

```
# Mevcut ✅
ReferenceError Property 'Element' doesn't exist js engine hermes  ✅ (JS_CRASH)
FATAL ERROR RCTFatalException ReferenceError  ✅ (JS_CRASH)
Unhandled JS Exception ReferenceError  ✅ (JS_CRASH)

# Gerçek veride doğrulanmış crash tipleri:
# - "ReferenceError: Property 'Element' doesn't exist, js engine: hermes" (50 instance, 9 dosya)
# - "TypeError: Cannot read property 'domain' of undefined, js engine: hermes" (4 instance)
🔲 TypeError: Cannot read property .* of undefined, js engine: hermes
# Bu ikinci crash tipi henüz engine'de yok — EKLENMELİ
```

---

## GSM Conflict

```
# Mevcut ✅ (DÜZELTILDI — eski pattern çok genişti)
GsmCallStateHandler setGsmCallState::gsmCallActive: true  ✅ (GSM_ACTIVE)
GsmCallStateHandler gsmCallRinging: true  ✅ (GSM_ACTIVE)
CallModule CallKitProxy gsmCallStateChanged  ✅ (GSM_ACTIVE)
audioSession/audio route interrupt/lost/phone  ✅ (GSM_ACTIVE)

# NOT: Eski "(?i)(GSM|cellular|phone\s*call|telephony).*(active|ringing)" 
# pattern'ı "RegSMSValidationAct" gibi irrelevant logları yakalıyordu.
# Yeni pattern'lar spesifik GsmCallStateHandler loglarını hedefliyor.
```

---

## Call Analytics (Ground Truth) — YENİ

```
# YENİ EKLENDİ ✅
CallAnalytics sendWithIncrement CallResult, X CallEndReason, Y  ✅ (CALL_ANALYTICS)
CallAnalytics handleGroupCall isMediaEstablished=X callInternalId=Y  ✅ (CALL_ANALYTICS)

# Bu pattern Android SDK'nın ürettiği kesin çağrı sonuçlarını yakalar.
# Metadata: call_result, end_reason, media_established, call_id
# Kullanım: Classification doğrulama, canonical state builder'da ground truth
```

---

## App Lifecycle

```
# Mevcut ✅
WakeLockManager acquireWakeLock  ✅ (WAKE_LOCK)
LaunchApp app launched  ✅ (APP_LAUNCH)
JitsiMeetActivity WebRTC logging  ✅ (APP_WAKE)
CallModule Jitsi-SDK WebRTCLogLevel  ✅ (APP_WAKE)
CallModule CallKitProxy providerDidBegin  ✅ (APP_WAKE)

# Gerçek veride görülen ama eklenmeyen:
# [AppStateManager] appLaunchType set to bgUnknown/fgManual/voipPush
# (voipPush zaten VOIP_PN_IOS olarak yakalanıyor)
```

---

## Ekleme Kuralları

1. **Mevcut RULES listesindeki sıra korunacak** — yeni kurallar EN SONA veya uygun kategori bloğuna eklenir
2. **first-match-wins**: Daha spesifik pattern → daha genel pattern sırası
3. Her yeni pattern'a `pattern_name` verilecek
4. Gerçek log dosyalarıyla test edilecek (data/ klasöründeki dosyalar)
5. Mevcut event'leri yakalayan pattern'lar değiştirilmeyecek — sadece yeni pattern eklenir
6. False positive riski yüksek olan pattern'lar düşük confidence ile eklenecek

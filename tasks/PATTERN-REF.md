# Pattern Genişletme Referans

> Event engine'e eklenecek yeni pattern'lar, kategori bazlı.

---

## PN / Push Notification

```
# Mevcut (event_engine/engine.py'de var)
FCM, onMessageReceived, VoIP push

# Eklenecek / Doğrulanacak
FirebaseMessaging
onMessageReceived.*voip
BipFcmListenerService
pushRegistry.*didReceiveIncomingPush
PayloadHandleBlock
ReportNewIncomingCall
reportNewIncomingCall
missed.call.*notification
incoming.call.*push
didReceiveRemoteNotification
APNs.*received
push.*payload.*call
```

---

## Call UI / CallKit

```
# Mevcut
CallKit, CXAnswerCallAction

# Eklenecek / Doğrulanacak
reportNewIncomingCall
CXStartCallAction
CXEndCallAction
CXSetHeldCallAction
incoming.call.screen
call.UI.shown
answer.action
decline.action
call.screen.*displayed
handleIncomingCall
CallNotificationManager
IncomingCallActivity
```

---

## Token

```
# Mevcut
hasToken, token ready, token missing

# Eklenecek / Doğrulanacak
hasToken\s*[:=]\s*true
hasToken\s*[:=]\s*false
token.*received
token.*delayed
token.*timeout
token.*expired
there is not pending call event to send
refreshToken
tokenRefresh
auth.*token.*ready
bearer.*token
```

---

## XMPP

```
# Mevcut
XMPP connected, authenticated, disconnect, timeout

# Eklenecek / Doğrulanacak
XMPP.*bind.*success
XMPP.*bind.*fail
XMPP.*reconnect
XMPP.*socket.*closed
XMPP.*socket.*error
XMPP.*DNS.*resolved
XMPP.*DNS.*failed
XMPP.*TLS.*handshake
XMPP.*stream.*error
smack.*exception
XMPPError
connection.*closed.*peer
ping.*timeout
keepalive.*failed
```

---

## Signaling

```
# Mevcut
initiate, RINGING, OFFER, ANSWER, Jingle, unreachable, missed, cancel

# Eklenecek / Doğrulanacak
handleInitiate
session-initiate
session-terminate
session-accept
content-add
content-modify
Jingle.*IQ.*timeout
Jingle.*IQ.*error
SDP.*offer.*created
SDP.*answer.*created
ICE.*candidate.*sent
ICE.*candidate.*received
RINGING.*sent
RINGING.*received
call.*terminated.*reason
call.*cancel.*reason
```

---

## ICE / WebRTC

```
# Mevcut
ICE checking, connected, failed, disconnected, timeout, DTLS

# Eklenecek / Doğrulanacak
ICE.*candidate.*pair
ICE.*nominated
ICE.*selected.*pair
ICE.*gathering
ICE.*complete
DTLS.*handshake.*started
DTLS.*handshake.*complete
DTLS.*handshake.*failed
SRTP.*error
WebRTC.*createOffer
WebRTC.*createAnswer
WebRTC.*setLocalDescription
WebRTC.*setRemoteDescription
RTCPeerConnection.*state
peerConnection.*failed
TURN.*allocation
TURN.*permission
STUN.*binding
```

---

## Media

```
# Mevcut
media established, media flowing

# Eklenecek / Doğrulanacak
audio.*track.*added
audio.*track.*removed
video.*track.*added
remote.*stream.*added
local.*stream.*added
media.*timeout
media.*interrupted
audio.*route.*change
speaker.*bluetooth.*headset
microphone.*permission.*denied
microphone.*access.*error
AVAudioSession
AudioManager
P2P.*established
P2P.*failed
media.*quality.*poor
```

---

## Network

```
# Mevcut
LTE, WiFi, network info

# Eklenecek / Doğrulanacak
network.*changed
network.*type.*LTE
network.*type.*5G
network.*type.*WiFi
network.*type.*3G
network.*type.*EDGE
network.*lost
network.*available
connectivity.*changed
socket.*timeout
socket.*error
socket.*closed
connection.*timeout
DNS.*timeout
DNS.*error
DNS.*resolved
no.*internet
airplane.*mode
reachability.*changed
NWPathMonitor
ConnectivityManager
```

---

## Crash / Exception

```
# Mevcut
JS crash, Hermes crash

# Eklenecek / Doğrulanacak
exception.*fatal
crash.*report
ANR.*detected
Application.*Not.*Responding
native.*crash
EXC_BAD_ACCESS
SIGABRT
SIGSEGV
stack.*trace
Uncaught.*exception
unhandled.*rejection
React.*Native.*crash
Hermes.*error
JSC.*crash
OOM.*OutOfMemory
low.*memory.*warning
memory.*pressure
```

---

## App Lifecycle

```
# Mevcut
app wake, app launch, wake lock

# Eklenecek / Doğrulanacak
applicationDidBecomeActive
applicationWillResignActive
applicationDidEnterBackground
applicationWillEnterForeground
onResume
onPause
onStop
onDestroy
app.*killed
app.*terminated
battery.*optimization
doze.*mode
background.*restriction
```

---

## Ekleme Kuralları

1. **Mevcut RULES listesindeki sıra korunacak** — yeni kurallar EN SONA veya uygun kategori bloğuna eklenir
2. **first-match-wins**: Daha spesifik pattern → daha genel pattern sırası
3. Her yeni pattern'a `pattern_name` verilecek
4. Gerçek log dosyalarıyla test edilecek (data/ klasöründeki dosyalar)
5. Mevcut event'leri yakalayan pattern'lar değiştirilmeyecek — sadece yeni pattern eklenir
6. False positive riski yüksek olan pattern'lar düşük confidence ile eklenecek

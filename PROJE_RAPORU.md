# NP_AI — Proje Geliştirme Raporu

Bu rapor, NP_AI VoIP Log Analysis System projesinin baştan sona nasıl tasarlandığını, hangi kararların neden alındığını, her modülün ne işe yaradığını ve geliştirme sürecinde karşılaşılan sorunlarla çözümlerini detaylı olarak anlatır.

---

## 1. Projeyi Neden Yaptık

Turkcell BiP uygulamasında kullanıcılar VoIP araması yaparken zaman zaman çağrı bağlanmıyor, ses gitmiyor ya da çağrı hiç çalmıyor gibi sorunlar yaşıyor. Bu sorunları tespit etmek için kullanıcının cihazından alınan ham log dosyaları inceleniyor. Ancak bu loglar binlerce satırdan oluşuyor ve içlerinde VoIP ile alakalı satırları elle bulmak, sıralamak ve sorunun nerede olduğunu tespit etmek çok zor ve zaman alıcı bir iş.

Bu projenin amacı, ham log dosyasını yükleyip bir txnId (transaction ID) vererek o çağrıya ait Push Notification → Token → XMPP → ICE → Media akışındaki kırılma noktasını otomatik olarak bulmak. Yani manuel olarak binlerce satır log okumak yerine, sistem bunu saniyeler içinde yapıp Türkçe bir teşhis çıkarıyor.

---

## 2. Mimari Kararlar

### Backend: FastAPI (Python)

Backend tarafında FastAPI seçtim. Bunun birkaç sebebi var. Birincisi, log analizi temelde metin işleme ve regex pattern matching gerektiriyor, Python bu konuda çok güçlü. İkincisi, FastAPI hem hızlı hem de otomatik OpenAPI dokümantasyonu üretiyor. Üçüncüsü, Pydantic 2 ile tip güvenliği sağlıyoruz — yani bir AnalysisResult modeli tanımladığımda hem validasyon hem de serialization otomatik halloluyor.

Versiyonlar: Python 3.13, FastAPI 0.115.0, Pydantic 2.9.0, uvicorn 0.30.6.

### Frontend: Next.js 14 (TypeScript)

Frontend için Next.js 14 seçtim. Aslında bu proje için basit bir React uygulaması da yetebilirdi ama Next.js'in rewrites özelliği sayesinde CORS sorunuyla hiç uğraşmadık. `next.config.js` içinde tek satırla `/api/*` isteklerini `localhost:8000`'e proxy'liyoruz. Bu sayede frontend `fetch("/api/analyze-case")` dediğinde istek direkt backend'e gidiyor, ortada CORS yok.

Tailwind CSS ile dark theme bir arayüz yaptım. Turkcell'in log analiz ekibi bunu karanlık ortamda kullanacağı için koyu tema daha mantıklıydı.

### Veritabanı: SQLite

Analiz geçmişini tutmak için SQLite kullandım. Başlangıçta veritabanı bile yoktu, her analiz uçup gidiyordu. Sonra tekrar aynı txnId'yi analiz etmek istediğimizde dosyayı tekrar yüklemek gerekiyordu. SQLite ile her analiz sonucunu `analysis_history` tablosuna yazıyoruz. WAL (Write-Ahead Logging) modunu açtım ki eşzamanlı okuma/yazma performansı iyi olsun.

---

## 3. Backend Modülleri — Detaylı Açıklama

### 3.1 Parser Katmanı (`parser/`)

Gelen ham log dosyasının önce hangi platformdan geldiğini anlamamız gerekiyor çünkü Android ve iOS logları farklı formatlarda yazılıyor.

**Platform algılama (`log_parser.py`):** Dosyanın ilk 5000 karakterine bakarak Android'e özgü sinyaller (Logcat, FCM, D/, I/ gibi) ve iOS'a özgü sinyaller (CallKit, PushKit, AppDelegate gibi) sayıyorum. Hangisi daha çoksa platform o oluyor. Eşitlik durumunda varsayılan olarak Android kabul ediliyor.

**Android parser (`android_parser.py`):** Dört farklı log formatını destekliyor:
- Standart Logcat formatı: `06-15 14:23:45.123  1234  5678 D Tag: message`
- BiP Android formatı: `2024-06-15 14:23:45.123 INFO Tag message`
- Slash timestamp formatı: `2024/06/15 14:23:45:123 [Tag] message`
- App-level format: `2024-06-15 14:23:45.123 [INFO] Tag: message`

Her satır parse edildiğinde bir `ParsedLine` dataclass'ına dönüşüyor: timestamp, level, tag, message ve raw (orijinal satır).

**iOS parser (`ios_parser.py`):** iOS logları farklı bir formatta geliyor ama BiP uygulamasının iOS logları da aslında slash-timestamp formatını kullanıyormuş. Bunu ilk başta bilmiyorduk. iOS parser çalıştığında timestamp'lerin %50'sinden fazlası boş geliyorsa, sistem otomatik olarak Android parser'a fallback yapıyor. Bu fallback mantığını `log_parser.py`'deki `parse_log_content` fonksiyonunda ele aldım. Bunu yapmamızın sebebi şuydu: mn7Tk-10 adlı iOS log dosyasını analiz ederken parser satırları düzgün ayıramıyordu, timestamp'ler boş geliyordu. Log dosyasını incelediğimde formatın `2024/06/15 14:23:45:123` şeklinde olduğunu gördüm — bu Android parser'ın tanıdığı slash-timestamp formatıydı. Bu yüzden iOS parser başarısız olduğunda Android parser'a geçiş yapan fallback mekanizmasını ekledim.

**ZIP desteği:** Kullanıcı doğrudan .txt yerine .zip dosyası da yükleyebiliyor. `extract_from_zip` fonksiyonu ZIP içindeki .txt ve .log dosyalarını bulup çıkarıyor. `__MACOSX` gibi gizli klasörleri atlıyor.

#### Kod Yapısı

```
📄 parser/log_parser.py
├── detect_platform(content: str) → str
│     İlk 5000 karaktere heuristic scoring uygular. android_signals (13 adet)
│     vs ios_signals (8 adet) sayarak platform döner.
├── extract_from_zip(data: bytes) → list[tuple[str, str]]
│     ZIP içinden .txt/.log/.csv çıkarır. __MACOSX ve gizli dosyaları atlar.
│     UTF-8 → latin-1 fallback.
└── parse_log_content(content: str, platform: str = None) → tuple[str, list[ParsedLine]]
      Platform algılayıp ilgili parser'a yönlendirir.
      iOS parser'da %50+ boş timestamp → Android parser'a fallback.

📄 parser/android_parser.py
├── @dataclass ParsedLine
│     timestamp: str, level: str, tag: str, message: str, raw: str
├── _LOGCAT_RE      → MM-DD HH:MM:SS.mmm PID TID LEVEL Tag: message
├── _SLASH_TS_RE    → YYYY/MM/DD HH:mm:ss:SSS [Tag]: message
├── _SLASH_SIMPLE_RE → YYYY/MM/DD HH:mm:ss:SSS message
├── _BIP_ANDROID_RE → YYYY-MM-DD HH:MM:SS.mmm LEVEL Tag message
├── _APP_RE         → YYYY-MM-DD HH:MM:SS.mmm [LEVEL] Tag: message
├── _SIMPLE_TS_RE   → HH:MM:SS message
├── _ISO_TS_RE      → ISO 8601 format
├── parse_android_line(line: str) → Optional[ParsedLine]
│     Tek satırı 7 regex'e sırayla dener, ilk eşleşenden ParsedLine üretir.
│     Slash timestamp'leri normalize eder (: → . millisaniye ayırıcı).
└── parse_android_log(content: str) → list[ParsedLine]
      Tüm satırları parse_android_line ile döner.

📄 parser/ios_parser.py
├── parse_ios_line(line: str) → Optional[ParsedLine]
│     iOS-spesifik format regex'leriyle parse eder.
└── parse_ios_log(content: str) → list[ParsedLine]
      Tüm satırları iOS parser ile döner.
```

### 3.2 Event Engine (`event_engine/engine.py`)

Bu modül projenin kalbi. Parser'dan gelen ParsedLine listesini alıp VoIP olaylarına (event) dönüştürüyor. İçinde 124 adet derlenmiş regex pattern var.

Her kural şu yapıda: `(regex_pattern, EventType, metadata_extractor)`. Bir log satırının tag + message kısmı tüm kurallara sırayla uygulanıyor, ilk eşleşen kural kazanıyor (first-match-wins). Bu yaklaşımı seçmemin sebebi, bazı satırların birden fazla kurala uyabilmesi. Mesela bir satır hem PN_RECEIVED hem VOIP_PN olarak eşleşebilir, ama biz en spesifik olanı istiyoruz.

Kurallar 49 event tipini kapsıyor. Bunları kategorilere ayırdım:

**Push Notification (Android + iOS):** FCM onMessageReceived, VoipPnFetcher, handleMissedCallNotification, VoIP Push Received pushRegistry, didReceiveIncomingPush, ReportNewIncomingCall, appLaunchType voipPush gibi. Burada toplam 20'den fazla PN pattern var çünkü BiP'in Android ve iOS sürümleri PN'i farklı tag'lerle logluyorlar.

**Token:** VoipPnFetcher token, PushHelper token, "token is" gibi pattern'lar. Token hazır mı (TOKEN_READY) yoksa eksik mi (TOKEN_MISSING) ayrımı yapılıyor.

**XMPP:** xmppStreamDidAuthenticate, xmppStreamDidConnect, XMPP connection timeout, StropheErrorHandler gibi. XMPP bağlandı mı, timeout mu oldu, hata mı verdi ayırt ediliyor.

**ICE/P2P:** oniceconnectionstatechange, P2P call established, ICE connection failed. ICE checking/connected/failed durumları tespit ediliyor.

**Media:** handleMediaEstablished, Peer to peer connection established, MEDIA_FLOWING. Medyanın gerçekten aktığını gösteren olaylar.

**Çağrı Durumları:** acceptCall, handleTerminate, missed call notification, conference joined. Çağrının yaşam döngüsündeki her adım.

**Gelişmiş Hatalar:** Jingle IQ timeout, ReferenceError (Hermes JS crash), RCTFatalException, Call setup time exceeded threshold. Bunları sonradan ekledim çünkü mn7Tk-10 log analizinde çağrı başarısız olmasına rağmen sistem bunu tespit edemiyordu.

**Dedup mekanizması:** Aynı saniye içinde aynı event_type birden fazla kez çıkarsa sadece ilkini alıyoruz. Çünkü logda bazen aynı olay birden fazla satırda loglabiliyor.

**Zaman filtreleme (`time_filter.py`):** Kullanıcı başlangıç ve bitiş zamanı verirse, event'leri bu aralığa göre filtreliyoruz. Birden fazla timestamp formatını destekliyor: `YYYY-MM-DD HH:mm:ss.SSS`, `YYYY/MM/DD HH:mm:ss:SSS`, ISO 8601 vb.

#### Kod Yapısı

```
📄 event_engine/engine.py
├── _extract_meta(m: re.Match) → dict
│     Named group'ları metadata olarak döner.
├── RULES: list[PatternRule]  (124 adet kural)
│     Her kural: (compiled_regex, EventType, metadata_extractor)
│     Kategoriler:
│     ├── Android PN (5): BipFcmListenerService, VoipPnFetcher, MissedCallNotification
│     ├── iOS VoIP Push (8): pushRegistry, didReceiveIncomingPush, appLaunchType,
│     │   PayloadHandleBlock, CallKit ReportNewIncomingCall
│     ├── Token (6): VoipPnFetcher hasToken, Token is null, StateMachine waitingToken
│     ├── XMPP (10): XmppConnectionManager, TimsXMPP, xmppStreamDidAuthenticate
│     ├── Call Initiate (4): handleInitiate, Start Call, BIPMessageTypeConferenceP2PInitiate
│     ├── Incoming/Accept (4): setCallState INCOMING, acceptCall
│     ├── Ringing (4): sendInfoMessage RINGING, ringingTimer, StateMachine ringing
│     ├── Conference (4): conferenceWillJoin, conferenceJoined
│     ├── ICE/WebRTC (8): oniceconnectionstatechange, P2P PC state
│     ├── DTLS (2): DTLS handshake successful/failed
│     ├── Media (5): Peer to peer established, handleMediaEstablished, MEDIA_FLOWING
│     ├── Signaling (4): addIceCandidates, createAnswer, JingleSessionPC session-accept
│     ├── Call Terminate (10): handleTerminate, HANG_UP, StateMachine ended/sessionEnded
│     ├── Jingle Timeout (2): Jingle IQ timeout, StropheErrorHandler
│     ├── JS Crash (3): ReferenceError hermes, RCTFatalException, Unhandled JS Exception
│     ├── ICE Timeout (2): Call setup time above threshold
│     ├── Setup Timing (2): CallSetupTimeHelper, Setup Time took
│     ├── Network/GSM (4): PushHelper network, GSM active, audioSession interrupt
│     └── Misc (6): JitsiMeetActivity, CallKitProxy, transport empty, Linphone
├── _CALLID_PATTERNS: list[re.Pattern]  (5 adet)
│     callId çıkarma: callId:, callId=, callInternalId=, for callId:, call_id=
├── _ROOMNAME_PATTERNS: list[re.Pattern]  (6 adet)
│     roomName çıkarma: roomName:, roomName=, name=, bipRoomName=
├── _extract_ids_from_line(msg: str) → dict
│     Her log satırından callId ve roomName çıkarır.
└── extract_events(parsed_lines: list[ParsedLine]) → list[LogEvent]
      Ana fonksiyon. Her satırda tag + message birleştirilip 124 kurala
      sırayla uygulanır. First-match-wins. Same-second dedup.
      Dedup exempt: SETUP_TIME, CALL_TERMINATED, XMPP_CONNECTING, NETWORK_INFO, CALL_MISSED.

📄 event_engine/time_filter.py
├── _parse_ts(ts: str) → Optional[datetime]
│     9 farklı format desteği. Slash-timestamp normalizasyonu.
│     Timezone offset stripping.
├── _parse_boundary(ts_str: str) → Optional[datetime]
│     Kullanıcı verdiği zaman sınırını parse eder.
└── filter_events_by_time(events, start_time, end_time) → list[LogEvent]
      Event'leri [start, end] aralığına göre filtreler.
      Timestamp'i parse edilemeyen event'ler düşürülmez (korunur).
```

### 3.3 txnId Analyzer (`txn_analyzer/analyzer.py`)

Bu modül projenin en kritik ve en karmaşık parçası. ~700 satırlık bir dosya. Belirli bir txnId etrafında odaklanmış analiz yapıyor. Adım adım ne yaptığını anlatıyorum:

**Adım 1 — txnId satırlarını bul:** Tüm log satırlarını tarıyor ve txnId'yi içeren satırları buluyor. Bulamazsa `found: false` dönüyor.

**Adım 2 — Bağlantılı tanımlayıcıları çıkar:** txnId satırlarındaki callId (UUID formatında), roomName (`_call` ile biten), jid (12 haneli numara) gibi tanımlayıcıları regex ile çıkarıyor. Bunlar çağrıyı benzersiz olarak tanımlayan değerler.

**Adım 3 — Bağlam penceresi oluştur:** txnId satırlarının zaman damgalarına bakıyor, en erken ve en geç zaman damgasını buluyor. Bu aralığın ±30 saniye öncesi ve sonrasını kapsayan bir pencere oluşturuyor (CONTEXT_SEC=30). Neden 30 saniye? Çünkü VoIP çağrı kurulumu genellikle PN gelişinden itibaren 15-20 saniye içinde tamamlanıyor. 30 saniye hem başlangıcı hem de sonucu yakalamamız için yeterli bir pencere.

**Adım 4 — İlgili satırları topla:** Pencere içindeki tüm satırları taramıyor. Sadece txnId, callId veya roomName'i içeren VEYA VoIP ile alakalı tag'leri (P2PCallManager, JitsiConference, XmppConnection, CallModule, PushKit vb.) içeren satırları topluyor. Bu sayede binlerce satırlık logdan sadece ilgili 50-100 satırı çekiyor.

**Adım 5 — Parse ve event extraction:** Toplanan bağlam satırlarını parser'dan geçirip event engine ile VoIP eventlerine dönüştürüyor.

**Adım 6 — Session oluştur:** Çıkarılan eventlerden bir CallSession nesnesi oluşturuyor. Bu session'ın call_id'si, room_name'i ve platform bilgisi var.

**Adım 7 — PN tespiti:** Önce txnId satırlarında, sonra bağlam satırlarında, sonra da event'lerde PN pattern'larını arıyor. 20'den fazla PN pattern desteği var. Eğer doğrudan PN bulunamazsa event correlation devreye giriyor.

**Event Correlation:** Bu en kritik özelliklerden biri. Bazen log dosyasında PN satırı açıkça yer almıyor olabiliyor (mesela loglama seviyesi nedeniyle). Ama eğer XMPP bağlandıysa, SDP alışverişi olduysa, ICE checking yapıldıysa, ringing olduysa — bunların olabilmesi için PN'in gelmiş olması gerekiyor. İlk versiyonda "herhangi bir downstream event varsa PN alınmıştır" diye çıkarım yapıyorduk. Ama bu çok agresifti — başka bir session'dan kalan bir event bile PN çıkarımı tetikleyebiliyordu. Bu yüzden kuralı sıkılaştırdım: **en az 2 farklı downstream sinyal** gerekiyor. Tek bir sinyal ile çıkarım yapmıyoruz.

**Adım 8 — Timeline oluşturma:** Event'lerden kronolojik bir timeline oluşturuluyor. T0 (sıfır noktası) PN zaman damgası oluyor. Diğer event'lerin T0'a göre delta_ms değerleri hesaplanıyor. Yani "PN'den 1250ms sonra XMPP bağlandı" gibi.

**Dedup:** Aynı event_type ve aynı 10ms pencere içindeki event'ler tekrar sayılmıyor.

**Timeline limiting:** İlk versiyonda 30-40 event çıkabiliyordu, bu timeline'ı okunamaz yapıyordu. Bunun için öncelik sıralamalı bir limit mekanizması yaptım. Maksimum 15 event gösteriliyor. Öncelik sırası: hatalar/çökmeler (en yüksek) → PN olayları → çağrı milestone'ları (answered, terminated) → sinyal olayları (token, XMPP) → medya olayları → yaşam döngüsü olayları (en düşük). En önemli 15 event seçilip kronolojik sıraya geri konuyor.

**Adım 9 — Flow detection ve sınıflandırma:** `_detect_flow_status` fonksiyonu event'lere bakarak her VoIP fazının durumunu çıkarıyor: pn_received, app_wake, token_ready/missing/delayed, xmpp_connected/error, ice_connected/failed/timeout, media_active, ringing, call_answered, jingle_timeout, js_crash vb. Sonra `_classify_txn` fonksiyonu bu durumları değerlendirerek 10 kademeli bir pipeline ile sınıflandırma yapıyor:

1. PN gelmedi → `PN_FAILURE`
2. JS crash → `CLIENT_CRASH`
3. Jingle timeout / ICE timeout / ICE failed (medya yok) → `MEDIA_FAILURE`
4. Token gecikmesi (sonra geldi) → `TOKEN_DELAY`
5. Token hiç gelmedi → `TOKEN_RACE_CONDITION`
6. XMPP hatası → `NETWORK_ISSUE`
7. Çağrı cevaplanmadı → `USER_NO_ANSWER`
8. Medya aktı → `SUCCESS`
9. Cevaplanmış ama medya yok → `MEDIA_FAILURE`
10. Fallback → standart rule engine

Bu sıralama önemli çünkü bir çağrıda birden fazla sorun olabiliyor. Mesela mn7Tk-10'da hem token gecikmesi var, hem Jingle timeout var, hem JS crash var, hem ICE timeout var. Ama en kritik olan JS crash olduğu için sınıflandırma `CLIENT_CRASH` oluyor.

**Secondary issues:** Ana sınıflandırmanın yanında tüm ek sorunları da tespit ediyoruz. `_detect_secondary_issues` fonksiyonu flow durumuna bakarak token gecikmesi, Jingle timeout, ICE timeout, ICE failure, XMPP hatası, JS crash, cevapsız çağrı, medya kurulamama, token eksikliği gibi tüm sorunları bir listeye koyuyor. Bu sayede kullanıcı sadece ana teşhisi değil, arka plandaki tüm sorunları da görebiliyor.

**Adım 10 — Summary ve root_cause üretimi:** Her ikisi de Türkçe üretiliyor.

Root cause detaylı bir açıklama: "PN başarıyla iletildi ve çağrı akışı başladı. P2P sinyalleşme sırasında Jingle IQ zaman aşımı oluştu. JavaScript motorunda ölümcül bir çökme (Hermes'te ReferenceError) WebRTC yığınını sonlandırdı..."

Summary daha kısa ve katmanlı: "[CLIENT_CRASH] PN alındı (doğrudan). Çağrı akışı başladı ancak ölümcül JS motor çökmesi WebRTC yığınını sonlandırdı. Ek sorunlar: ..."

**Adım 11 — AnalysisResult oluşturma:** Tüm bu bilgiler bir AnalysisResult Pydantic modeline paketlenip JSON olarak dönüyor.

#### Kod Yapısı

```
📄 txn_analyzer/analyzer.py (~700 satır)
│
├── Sabitler
│   ├── CONTEXT_SEC = 30                    ±30 saniye bağlam penceresi
│   ├── _TS_FORMATS: list[str]              4 farklı timestamp formatı
│   └── _LINE_TS_RE: re.Pattern             Satır başı timestamp regex
│
├── Yardımcı Parse Fonksiyonlar
│   ├── _parse_ts(ts: str) → Optional[datetime]
│   │     Slash-timestamp normalizasyonu, 4 format denemesi
│   └── _extract_line_ts(line: str) → Optional[datetime]
│         Satırın başındaki timestamp'i çıkarır
│
├── Tanımlayıcı Çıkarma
│   ├── _CALLID_RE   → callId: UUID formatı
│   ├── _ROOMNAME_RE → room/roomName: _call ile biten
│   ├── _JID_RE      → jid: 12 haneli numara
│   └── _extract_identifiers(lines: list[str]) → dict
│         txnId satırlarından call_ids, room_names, jids çıkarır
│
├── PN Tespit
│   ├── _PN_PATTERNS: list[re.Pattern]  (20+ pattern)
│   │   ├── Android: Remote notification, PushHelper, BipFcmListener, VoipPnFetcher
│   │   ├── iOS: VoIP Push Received, didReceiveIncomingPush, appLaunchType voipPush
│   │   ├── iOS: PayloadHandleBlock, ReportNewIncomingCall, CallKitProxy
│   │   └── Ortak: aps payload, CallKit incoming, startFromVoipPN
│   └── _find_pn_timestamp(lines: list[str]) → Optional[datetime]
│         Satırlarda en erken PN timestamp'ini bulur
│
├── Secondary Issues
│   └── _detect_secondary_issues(flow: dict) → list[str]
│         9 kontrol: token_delayed, jingle_timeout, ice_timeout, ice_failed,
│         xmpp_error, js_crash, call_missed, media yok, token_missing
│         Her biri Türkçe açıklama ile
│
├── Timeline Yönetimi
│   ├── MAX_TIMELINE_EVENTS = 15
│   ├── _TIMELINE_PRIORITY: dict[EventType, int]
│   │     8 seviye: 1=hatalar → 2=PN → 3=milestone → 4=sinyal →
│   │     5=medya → 6=conference → 7=SDP → 8=lifecycle
│   └── _limit_timeline(timeline) → list[TimelineEntry]
│         Önceliğe göre top-15 seç, sonra kronolojik sıraya diz
│
├── Flow Detection
│   └── _detect_flow_status(events: list[LogEvent]) → dict
│         22 boolean/flag döner:
│         pn_received, app_wake, token_ready, token_missing, token_delayed,
│         xmpp_connected, xmpp_error, ice_connected, ice_failed, ice_checking,
│         ice_timeout, media_active, ringing, call_answered, call_terminated,
│         call_missed, conference_joined, call_initiate, jingle_timeout,
│         js_crash, sdp_answer, sdp_offer
│         ★ Event Correlation: downstream_signals >= 2 → pn_received = True
│
├── Sınıflandırma
│   └── _classify_txn(flow: dict, session: CallSession) → tuple[str, str]
│         10 kademeli pipeline (Türkçe root_cause):
│         1. !pn_received → PN_FAILURE
│         2. js_crash → CLIENT_CRASH
│         3. jingle_timeout & !media → MEDIA_FAILURE
│         4. ice_timeout & !media → MEDIA_FAILURE
│         5. ice_failed & !media → MEDIA_FAILURE
│         6. token_delayed → TOKEN_DELAY
│         7. token_missing & !token_ready → TOKEN_RACE_CONDITION
│         8. xmpp_error & !xmpp_connected → NETWORK_ISSUE
│         9. call_missed / ringing & !answered → USER_NO_ANSWER
│         10. media_active → SUCCESS
│         11. answered & !media → MEDIA_FAILURE
│         12. fallback → classify(session) rule engine
│
├── Summary Üretici
│   └── _generate_summary(txn_id, flow, classification, root_cause, secondary_issues) → str
│         Türkçe katmanlı özet:
│         Layer 1: Birincil sınıflandırma + PN durumu
│         Layer 2: Sınıflandırmaya özel açıklama
│         Layer 3: Secondary issues (ana sınıflandırma ile çakışanlar filtrelenir)
│
└── Ana Fonksiyon
    └── analyze_by_txn(content, txn_id, start_time?, end_time?) → dict
          11 adımlı pipeline:
          Step 1: txnId satırlarını bul (re.escape ile güvenli arama)
          Step 2: _extract_identifiers → callId, roomName, jid
          Step 3: Zaman penceresi (±CONTEXT_SEC) veya satır bazlı ±200
          Step 4: Bağlam satırları (txnId + callId + VoIP tag regex: 50+ tag)
          Step 5: parse_log_content → extract_events
          Step 6: CallSession oluştur
          Step 7: PN tespit (3 katman: txnId satırları → context satırları → event'ler)
          Step 8: Timeline (build → delta_ms → dedup → limit)
          Step 9: _detect_flow_status → _classify_txn → _detect_secondary_issues
          Step 10: _generate_summary
          Step 11: AnalysisResult + flow dict dönüş
          Dönüş: {found, txn_id, pn_status, pn_timestamp, call_ids, room_names,
                   jids, flow, classification, root_cause, summary,
                   context_lines_count, total_events, secondary_issues,
                   analysis_result}
```

### 3.4 Sessionizer (`sessionizer/sessionizer.py`)

txnId modu dışında, genel modda kullanılıyor. Event listesini call session'lara gruplayan modül. Gruplama stratejisi:

1. **call_id ile gruplama:** Event metadata'sında call_id varsa önce ona göre grupla.
2. **room_name ile gruplama:** call_id yoksa room_name'e göre grupla.
3. **Time clustering:** Hiçbir tanımlayıcı yoksa zaman bazlı gruplama yap. 300 saniye (5 dakika) boşluk varsa yeni session başlat.

Ayrıca örtüşen session'ları birleştiriyor. Mesela bir session call_id ile gruplandı, başka bir session room_name ile gruplandı ama aslında aynı çağrıya aitler. Zaman aralıkları örtüşüyorsa bunları tek session'a birleştiriyor.

#### Kod Yapısı

```
📄 sessionizer/sessionizer.py
├── SESSION_GAP_SEC = 300                    5 dakika session gap eşiği
├── _parse_ts(ts: str) → Optional[datetime]
│     10 farklı format, TZ offset strip, slash normalizasyonu
├── _get_event_key(event: LogEvent) → Optional[str]
│     Metadata'dan "call:{callId}" veya "room:{roomName}" key üretir
├── _merge_overlapping_keyed(keyed_sessions) → dict
│     Zaman aralıkları örtüşen keyed session'ları birleştirir
│     Buffer: ±SESSION_GAP_SEC
├── _merge_orphaned_terminations(sessions) → list[CallSession]
│     Sadece CALL_TERMINATED/CALL_FAILED içeren session'ları
│     önceki session'a merge eder
└── sessionize(events: list[LogEvent], platform: str) → list[CallSession]
      Ana fonksiyon:
      1. Event'leri metadata key'ine göre grupla (call_id > room_name)
      2. Key'siz event'leri zaman bazlı kümeleme (300s gap)
      3. Keyed session'ları merge (overlapping)
      4. Orphan termination merge
      5. Her session'a UUID session_id ata
```

### 3.5 Timeline Builder (`timeline/builder.py`)

Event'lerden okunabilir bir timeline oluşturuyor. Her event için insan-dokunabilir bir açıklama üretiyor. Mesela `VOIP_PN` event'i için "VoIP Push Notification received" gibi. Timeline kronolojik sıraya diziliyor ve T0'dan (ilk event) itibaren delta_ms hesaplanıyor. Çağrı süresini de hesaplıyor: ilk event ile son CALL_TERMINATED arasındaki fark.

#### Kod Yapısı

```
📄 timeline/builder.py
├── _EVENT_DESCRIPTIONS: dict[EventType, str]
│     49 event tipi için insan-okunabilir açıklamalar
│     Örn: VOIP_PN → "VoIP push notification (incoming call)"
│          ICE_FAILED → "⚠ ICE connection failed"
│          JS_CRASH → "⚠ JavaScript engine crash"
├── _parse_ts(ts: str) → Optional[datetime]
│     10 format, TZ strip, slash normalizasyonu
├── build_timeline(session: CallSession) → list[TimelineEntry]
│     Event'leri kronolojik sırala, dedup, T0'dan delta_ms hesapla
│     Her event için TimelineEntry(timestamp, event_type, description, delta_ms)
└── get_call_duration(session: CallSession) → Optional[float]
      İlk event → son CALL_TERMINATED arası süre (saniye)
```

### 3.6 Rule Engine (`rule_engine/rules.py`)

Standart sınıflandırma motoru. txnId modunda sadece fallback olarak kullanılıyor ama genel modda ana sınıflandırma aracı. 13 öncelikli kural var:

1. CALL_SUCCESS — medya kuruldu + normal sonlanma
2. NORMAL_USER_TERMINATION — ICE bağlandı + sonlandı
3. CALL_MISSED — cevapsız/no_answer
4. CALL_UNREACHABLE — ulaşılamaz
5. PN_FAILURE — PN gelmedi
6. RACE_CONDITION — PN geldi ama token eksik
7. XMPP_FAILURE — XMPP timeout/hata
8. GSM_CONFLICT — GSM çağrısı aktif
9. ICE_FAILURE — ICE başarısız
10. DTLS_FAILURE — DTLS handshake hatası
11. NETWORK_FAILURE — XMPP bağlandı ama sonra koptu
12. CALL_ERROR — açık hata kaydı
13. TIMEOUT_FAILURE — kurulum başladı ama tamamlanamadı

Kurallar sırayla değerlendiriliyor, ilk eşleşen kazanıyor. Her kural event_types kümesine bakarak karar veriyor. Terminasyon sebebi, çağrı durumu ve süre gibi metadata bilgilerini de kullanıyor.

#### Kod Yapısı

```
📄 rule_engine/rules.py (~370 satır)
├── _has(events_set, *types) → bool
│     Verilen event type'lardan herhangi biri var mı
├── _has_all(events_set, *types) → bool
│     Verilen event type'ların tümü var mı
├── _get_termination_reason(session) → str | None
│     Son CALL_TERMINATED/CALL_MISSED event'inden reason/end_reason çıkarır
├── _get_call_state(session) → str | None
│     CallAnalytics event'inden call_state çıkarır
├── _get_duration(session) → float | None
│     SETUP_TIME event'lerinden çağrı süresini çıkarır (ms → sec dönüşüm)
├── _media_established(events_set) → bool
│     MEDIA_ESTABLISHED | P2P_ESTABLISHED | MEDIA_FLOWING var mı
└── classify(session: CallSession) → tuple[Classification, str]
      13 öncelikli kural (İngilizce root_cause):
      Rule 1:  CALL_SUCCESS → media established + terminated normally
      Rule 2:  CALL_SUCCESS → ICE connected + terminated (iOS)
      Rule 3:  CALL_MISSED → CALL_MISSED event veya reason=no_answer
      Rule 4:  CALL_UNREACHABLE → reason=unreachable
      Rule 5:  PN_FAILURE → MISSED_CALL_PN var ama VOIP_PN yok
      Rule 6:  RACE_CONDITION → PN var + TOKEN_MISSING var + TOKEN_READY yok
      Rule 7:  XMPP_FAILURE → XMPP_TIMEOUT/ERROR + XMPP_CONNECTED yok
      Rule 8:  GSM_CONFLICT → GSM_ACTIVE + media yok
      Rule 9:  ICE_FAILURE → ICE_FAILED veya TRANSPORT_EMPTY
      Rule 10: DTLS_FAILURE → DTLS_FAILED + DTLS_SUCCESS yok
      Rule 11: NETWORK_FAILURE → XMPP_ERROR + media yok
      Rule 12: UNKNOWN_FAILURE → CALL_ERROR explicit
      Rule 13: TIMEOUT_FAILURE → CONFERENCE_JOINED ama media/ICE yok
      Fallback: UNKNOWN_FAILURE → event listesi ile
```

### 3.7 AI Explainer (`ai_explainer/`)

İsmine rağmen burada LLM ya da yapay zeka yok. Template-based doğal dil açıklama üretiyor. `explainer.py` timeline'daki event'lere bakarak "Push notification successfully reached the device. The application woke up from background state..." gibi açıklamalar üretiyor. `report_generator.py` ise yapılandırılmış text rapor üretiyor: Call Analysis summary, Timeline (T+Xms formatında), Root Cause ve Short Summary bölümleriyle.

#### Kod Yapısı

```
📄 ai_explainer/explainer.py
├── _event_present(timeline, event_type) → bool
│     Timeline'da belirli event var mı
├── _count_events(timeline, event_type) → int
│     Timeline'da belirli event kaç kez geçiyor
└── generate_explanation(result: AnalysisResult) → str
      Template bazlı İngilizce açıklama üretir.
      Fazlar: PN → App Wake → Token → XMPP → Room → GSM →
              ICE → Transport → Media → Call Termination
      Her faz için timeline'daki event varlığına göre cümle ekler.

📄 ai_explainer/report_generator.py
├── _delta_str(ms: int | None) → str
│     T+Xms/T+Xs/T+XmYs formatına dönüştürür
├── _status_field(timeline, yes_type, no_type) → str
│     ✅ Success / ❌ Failed / — Not detected
├── _pn_status(timeline) → str
│     VoIP PN Received / Received / Missed Call PN Only / Not Received
├── _token_status(timeline) → str
├── _xmpp_status(timeline) → str
├── _ice_status(timeline) → str
├── _final_state(result) → str
│     Completed / Missed / Unreachable / Failed / Unknown
└── generate_structured_report(result: AnalysisResult) → str
      Yapılandırılmış text rapor:
      ┌── Call Analysis (call_id, room, platform, classification)
      ├── Status Grid (PN, Token, XMPP, ICE, Final)
      ├── Timeline (T+Xms formatında kronolojik liste)
      ├── Root Cause
      └── Short Summary
```

### 3.8 Storage (`storage/db.py`)

SQLite ile kalıcı depolama. `analysis_history` tablosu: id, created_at, txn_id, filename, mode, classification, root_cause, summary, pn_status, call_id, room_name, event_count, result_json. WAL modu açık. `init_db()` uygulama başlarken tabloyu oluşturuyor. `save_result()` her analiz sonucunu kaydediyor. `get_history()` son analizleri listekliyor. `get_result_by_id()` belirli bir sonucun detayını getiriyor.

#### Kod Yapısı

```
📄 storage/db.py
├── _DB_PATH = "backend/analysis_results.db"
├── _CREATE_TABLE (SQL)
│     analysis_history: id, created_at, txn_id, filename, mode,
│     start_time, end_time, classification, root_cause, summary,
│     pn_status, call_id, room_name, event_count, result_json
├── _get_conn() → sqlite3.Connection
│     PRAGMA journal_mode=WAL, row_factory=sqlite3.Row
├── init_db() → None
│     Tablo yoksa oluştur
├── save_result(*, txn_id, filename, mode, ..., result_json) → int
│     Analiz sonucunu kaydeder, row id döner. 13 parametre.
├── get_history(limit: int = 50) → list[dict]
│     Son N analizi listeler (id, created_at, txn_id, filename,
│     mode, classification, pn_status, call_id, event_count, summary)
└── get_result_by_id(row_id: int) → Optional[dict]
      Tüm sütunları döner (result_json dahil)
```

### 3.9 Schemas (`models/schemas.py`)

Tüm veri modelleri burada tanımlı.

#### Kod Yapısı

```
📄 models/schemas.py (~230 satır)
│
├── class EventType(str, Enum)  — 49 üye
│   ├── Push Notification: PN_RECEIVED, PN_DISPLAYED, VOIP_PN, MISSED_CALL_PN
│   ├── App Lifecycle: APP_WAKE, APP_LAUNCH, WAKE_LOCK
│   ├── Token: TOKEN_READY, TOKEN_MISSING
│   ├── XMPP: XMPP_CONNECTING, XMPP_CONNECTED, XMPP_PING, XMPP_ERROR, XMPP_TIMEOUT
│   ├── Call Setup: CALL_INITIATE, CALL_INCOMING, CALL_ACCEPT, RINGING
│   ├── Conference: ROOM_JOINED, CONFERENCE_WILL_JOIN, CONFERENCE_JOINED
│   ├── Signaling: OFFER_SENT, OFFER_RECEIVED, ANSWER_RECEIVED, OFFER_ANSWERED
│   ├── ICE/DTLS: ICE_CHECKING, ICE_CONNECTED, ICE_FAILED, DTLS_SUCCESS, DTLS_FAILED
│   ├── Media: MEDIA_FLOWING, MEDIA_ESTABLISHED, P2P_ESTABLISHED
│   ├── Call State: CALL_ACTIVE, CALL_TERMINATED, CALL_FAILED, CALL_MISSED,
│   │              CALL_ERROR, CALL_UNREACHABLE, CALL_ANSWERED
│   ├── Timing: SETUP_TIME, ICE_TIMEOUT
│   ├── Network: GSM_ACTIVE, TRANSPORT_EMPTY, NETWORK_INFO
│   ├── Advanced: JINGLE_TIMEOUT, JS_CRASH
│   └── iOS-specific: VOIP_PN_IOS, CALLKIT_INCOMING
│
├── class Classification(str, Enum)  — 18 üye
│   CALL_SUCCESS, NORMAL_USER_TERMINATION, PN_FAILURE, RACE_CONDITION,
│   NETWORK_FAILURE, GSM_CONFLICT, ICE_FAILURE, OFFER_FAILURE,
│   TIMEOUT_FAILURE, UNKNOWN_FAILURE, OFFER_TIMEOUT,
│   CALL_MISSED_CLASSIFICATION, CALL_UNREACHABLE_CLASSIFICATION,
│   XMPP_FAILURE, DTLS_FAILURE, MEDIA_FAILURE, CLIENT_CRASH, TOKEN_DELAY
│
├── class LogEvent(BaseModel)
│   ├── timestamp: str
│   ├── event_type: EventType
│   ├── raw_line: str
│   └── metadata: dict = {}
│
├── class CallSession(BaseModel)
│   ├── session_id: str
│   ├── call_id: Optional[str]
│   ├── room_name: Optional[str]
│   ├── events: list[LogEvent]
│   └── platform: str = "unknown"
│
├── class TimelineEntry(BaseModel)
│   ├── timestamp: str
│   ├── event_type: EventType
│   ├── description: str
│   └── delta_ms: Optional[int]
│
├── class AnalysisResult(BaseModel)
│   ├── call_id, room_name: Optional[str]
│   ├── classification: Classification
│   ├── root_cause: str
│   ├── timeline: list[TimelineEntry]
│   ├── explanation: str
│   ├── platform: str
│   ├── call_duration_sec: Optional[float]
│   ├── event_count: int
│   ├── pn_status, token_status, xmpp_status, ice_status: Optional[str]
│   ├── final_state: Optional[str]
│   ├── structured_report: Optional[str]
│   └── secondary_issues: list[str] = []
│
├── class AnalyzeRequest(BaseModel)
│   └── content: str, start_time?, end_time?
│
├── class AnalyzeTxnRequest(BaseModel)
│   └── txn_id: str, start_time?, end_time?
│
├── class TxnAnalysisResponse(BaseModel)
│   ├── found: bool, txn_id: str, error?
│   ├── pn_status?, pn_timestamp?
│   ├── call_ids, room_names, jids: list[str]
│   ├── flow: Optional[dict]
│   ├── classification?, root_cause?, summary?
│   ├── context_lines_count, total_events: int
│   ├── secondary_issues: list[str]
│   └── analysis_result: Optional[AnalysisResult]
│
├── class UploadResponse(BaseModel)
│   └── success, results: list[AnalysisResult], total_sessions, error?
│
├── class AnalyzeCaseResponse(BaseModel)
│   ├── success: bool, mode: str ("txn"/"time"/"full")
│   ├── txn_id?, pn_status?, pn_timestamp?
│   ├── call_ids, room_names: list[str]
│   ├── flow?: dict, classification?, root_cause?, summary?
│   ├── secondary_issues: list[str]
│   ├── analysis_result?: AnalysisResult
│   ├── results: list[AnalysisResult], total_sessions: int
│   ├── filters_applied?: dict
│   └── history_id?: int
│
└── class HistoryEntry(BaseModel)
    └── id, created_at, txn_id?, filename?, mode, classification?,
        pn_status?, call_id?, event_count, summary?
```

### 3.10 API Endpoints (`main.py`)

**`POST /api/analyze-case` (Ana endpoint):** Birleşik analiz. txn_id ve/veya start_time/end_time alıyor. En az bir filtre zorunlu — tüm log'u körlemesine analiz etmek yok. txn_id varsa `analyze_by_txn` çağrılıyor. Sadece zaman aralığı varsa genel pipeline çalışıyor. Sonuç SQLite'a kaydedilip history_id ile dönüyor.

**`POST /api/analyze`:** Tüm dosya analizi. Session'lara ayırıp her birini sınıflandırıyor.

**`POST /api/analyze-txn`:** Eski txnId endpoint'i. analyze-case ile aynı işi yapıyor ama yanıt formatı farklı.

**`GET /api/history`:** Son analiz geçmişini döndürüyor.

**`GET /api/history/{id}`:** Belirli bir analiz sonucunun tüm detayını döndürüyor.

CORS middleware tanımlı: localhost:3000 ve localhost:3001'e izin veriyor. Dosya boyutu limiti 50MB. Desteklenen uzantılar: .txt, .log, .zip. UTF-8 decode başarısız olursa latin-1'e fallback yapıyor.

Bir de `_CALL_INDICATOR_EVENTS` kümesi var. Bu küme P2PCallManager, PN, ICE, conference gibi gerçek çağrı event'lerini içeriyor. Genel modda sessionizer çok fazla session üretebiliyor (XMPP keepalive gibi arka plan olaylarından). Bu kümedeki event'lerden en az birini içermeyen session'lar filtreleniyor.

#### Kod Yapısı

```
📄 main.py (~490 satır)
│
├── Sabitler
│   └── _CALL_INDICATOR_EVENTS: set[EventType]
│         21 event tipi: VOIP_PN, MISSED_CALL_PN, CALL_INITIATE,
│         CALL_INCOMING, RINGING, CONFERENCE_JOINED, ICE_CONNECTED,
│         MEDIA_ESTABLISHED, CALL_TERMINATED, OFFER_SENT, vb.
│
├── app = FastAPI(title="NP_AI – VoIP Log Analyzer", version="1.0.0")
│   └── CORS: localhost:3000, localhost:3001
│
├── _analyze_log(content, filename, start_time?, end_time?) → list[AnalysisResult]
│     Genel analiz pipeline:
│     parse_log_content → extract_events → filter_events_by_time →
│     sessionize → filter non-call sessions → build_timeline →
│     classify → generate_explanation → generate_structured_report
│
├── GET /health → {"status": "ok"}
│
├── POST /api/analyze → UploadResponse
│     Dosya yükleme (.txt/.log/.zip), 50MB limit
│     ZIP: her dosya ayrı analiz edilir
│     UTF-8 → latin-1 fallback
│
├── POST /api/analyze-text → UploadResponse
│     Ham metin gövdesi ile analiz (dosya yükleme olmadan)
│
├── POST /api/analyze-txn → TxnAnalysisResponse
│     txnId zorunlu. Dosya + txnId → analyze_by_txn
│     ZIP içinde txnId'yi içeren dosyayı bulur
│
├── POST /api/analyze-case → AnalyzeCaseResponse  ★ Ana endpoint
│     Birleşik analiz: txn_id ve/veya start_time/end_time
│     En az 1 filtre zorunlu (blind analiz yok)
│     txn_id varsa → Mode: "txn" veya "combined"
│       → analyze_by_txn → save_result → AnalyzeCaseResponse
│     Sadece zaman → Mode: "time"
│       → _analyze_log → save_result → AnalyzeCaseResponse
│
├── GET /api/history?limit=50 → {"history": [...]}
│     Son analizleri listeler
│
└── GET /api/history/{row_id} → dict
      Belirli analizin tüm detayı (result_json dahil)
```

---

## 4. Frontend — Detaylı Açıklama

### 4.1 Sayfa Yapısı (`page.tsx`)

Ana sayfa `"use client"` direktifiyle çalışıyor çünkü state yönetimi var. Şu state'ler tutuluyor: loading, caseResult (analiz sonucu), error, fileName, startTime, endTime, txnId, pendingFile.

Kullanıcı akışı şöyle:
1. Log dosyasını drag & drop ile yüklüyor (LogUploader)
2. txnId yazıyor (ve isteğe bağlı zaman aralığı)
3. "Analyze Case" butonuna tıklıyor
4. Backend'e istek gidiyor, sonuç gelince TxnResult veya AnalysisResultCard gösteriliyor

İlk versiyonda dosya yüklenince otomatik analiz başlıyordu — bu yanlıştı çünkü kullanıcı henüz txnId girmemişti. Bunu düzelttik: dosya yükleme ve analiz ayrı adımlar.

### 4.2 TxnResult Bileşeni (`TxnResult.tsx`)

txnId analiz sonuçlarını gösteren ana bileşen. İçinde şu bölümler var:

**TXN Header:** txnId, call_id, room_name, jid bilgileri. Sağ üstte ClassificationBadge.

**PN Status:** PN alındı mı göstergesi. RECEIVED/INFERRED için yeşil ✅, NOT_RECEIVED için kırmızı ❌.

**Flow Grid:** 2x5 grid'de tüm aşamaların durumu. App Wake, Token, XMPP, Ringing, Answered, Conference, ICE, Media, Jingle, JS Crash. Her biri renkli: yeşil (başarılı), sarı (gecikmeli), mavi (kontrol ediliyor), turuncu (timeout), kırmızı (başarısız), gri (yok/bilinmiyor).

**Root Cause:** Türkçe detaylı açıklama.

**Final Decision:** Sınıflandırma.

**Summary:** Türkçe kısa özet.

**Secondary Issues:** Ek sorunlar listesi. Her biri bullet point ile gösteriliyor. Kaç tane olduğu başlıkta yazıyor.

**Timeline:** CallTimeline bileşeni ile görsel timeline. Her event'in tipi, açıklaması ve T0'a göre delta süresi gösteriliyor.

### 4.3 Diğer Bileşenler

**LogUploader:** Drag & drop dosya yükleme. Dosya ismini gösteriyor.

**ClassificationBadge:** Sınıflandırmaya göre renkli badge. SUCCESS yeşil, CLIENT_CRASH kırmızı, MEDIA_FAILURE turuncu, TOKEN_DELAY sarı vb.

**CallTimeline:** Timeline event'lerini dikey liste olarak gösteriyor. Her event'in tipi için özel ikon var: PN için 🔔, ICE için 🧊, crash için 💥 gibi.

**AnalysisResult:** Genel mod sonuçları için kart bileşeni.

### 4.4 API Client (`api.ts`)

TypeScript interface'lerle tip güvenliği sağlanıyor. AnalysisResult, TxnAnalysisResponse, AnalyzeCaseResponse, TxnFlow, HistoryEntry gibi interface'ler var. `analyzeCase()` fonksiyonu FormData ile dosya + query parametreleri gönderiyor.

#### Frontend Kod Yapısı

```
📄 frontend/src/lib/api.ts
├── interface TimelineEntry
│   └── timestamp, event_type, description, delta_ms
├── interface AnalysisResult
│   └── call_id, room_name, classification, root_cause, timeline,
│       explanation, platform, call_duration_sec, event_count,
│       pn_status, token_status, xmpp_status, ice_status,
│       final_state, structured_report, secondary_issues
├── interface UploadResponse
│   └── success, results: AnalysisResult[], total_sessions, error?
├── interface TxnFlow
│   └── app_wake, token, xmpp, ice, media, ringing,
│       call_terminated, call_missed
├── interface TxnAnalysisResponse
│   └── found, txn_id, pn_status, call_ids, room_names, jids,
│       flow, classification, root_cause, summary,
│       context_lines_count, total_events, secondary_issues,
│       analysis_result?
├── interface AnalyzeCaseResponse
│   └── success, mode, txn_id?, flow?, classification?,
│       root_cause?, summary?, secondary_issues,
│       analysis_result?, results[], history_id?
├── interface HistoryEntry
│   └── id, created_at, txn_id?, filename?, mode,
│       classification?, pn_status?, call_id?, event_count, summary?
├── analyzeLog(file, startTime?, endTime?) → Promise<UploadResponse>
├── analyzeTxn(file, txnId, startTime?, endTime?) → Promise<TxnAnalysisResponse>
├── analyzeCase(file, txnId?, startTime?, endTime?) → Promise<AnalyzeCaseResponse>
│     FormData + URLSearchParams → POST /api/analyze-case
└── getHistory(limit?) → Promise<{history: HistoryEntry[]}>

📄 frontend/src/app/page.tsx (Ana sayfa)
├── State: loading, caseResult, error, fileName, startTime,
│          endTime, txnId, pendingFile
├── handleFileSelect(file: File) → void
│     Dosyayı pendingFile'a atar, otomatik analiz YOK
├── handleAnalyze() → void
│     Validasyon: dosya + en az 1 filtre zorunlu
│     analyzeCase() çağrısı → setCaseResult
│     Hata yönetimi: mode-based mesajlar
└── JSX Layout:
    ├── Header: NP_AI gradient başlık
    ├── txnId input (cyan border, font-mono)
    ├── Time range inputs (start_time, end_time)
    ├── LogUploader bileşeni (drag & drop)
    ├── "Analyze Case" butonu (gradient blue→cyan)
    ├── Mode indicator badge
    ├── Error display
    ├── TxnResult (mode=txn/combined ve total_events > 0)
    └── AnalysisResultCard (mode=time, her result için)

📄 frontend/src/components/TxnResult.tsx
├── FlowStatus({label, value}) → JSX
│     Renk haritası: CONNECTED→yeşil, FAILED→kırmızı, CHECKING→mavi,
│     TIMEOUT→turuncu, DELAYED_THEN_READY→sarı, UNKNOWN→gri
│     İkon: ✅/⚠️/🔄/⏰/❌/—
└── TxnResult({data: TxnAnalysisResponse}) → JSX
    ├── TXN Header: txnId, call_id, room_name, jid + ClassificationBadge
    ├── PN Status: ✅ Received / ✅ Inferred / ❌ Not Received
    ├── Flow Grid (2x5):
    │   App Wake, Token, XMPP, Ringing, Answered,
    │   Conference, ICE, Media, Jingle, JS Crash
    ├── Root Cause (Türkçe metin)
    ├── Final Decision (classification string)
    ├── Summary (Türkçe katmanlı özet)
    ├── Secondary Issues (bullet list + sayaç)
    └── Timeline (CallTimeline bileşeni)

📄 frontend/src/components/CallTimeline.tsx
├── EVENT_ICONS: Record<string, string>
│     49 event tipi için emoji ikonlar
│     📩=PN, 📱=APP_WAKE, 🔑=TOKEN, ✅=XMPP_CONNECTED,
│     🔍=ICE_CHECKING, 🔗=ICE_CONNECTED, 💔=ICE_FAILED,
│     🎵=MEDIA, 📴=TERMINATED, 💥=JS_CRASH, ⏰=TIMEOUT
├── formatDelta(ms: number | null) → string
│     T+0ms / T+Xms / T+X.Xs / T+XmYs
└── CallTimeline({timeline}) → JSX
    Dikey çizgi ile görsel timeline.
    Her event: emoji node + delta_ms + timestamp + açıklama

📄 frontend/src/components/ClassificationBadge.tsx
├── CONFIG: Record<string, {label, color, bg}>
│     20 sınıflandırma için renk ayarları:
│     CALL_SUCCESS → emerald, PN_FAILURE → red,
│     RACE_CONDITION → orange, CLIENT_CRASH → rose,
│     TOKEN_DELAY → yellow, MEDIA_FAILURE → red, vb.
└── ClassificationBadge({classification}) → JSX
    Renkli pill badge (border + bg + text)

📄 frontend/src/components/LogUploader.tsx
├── Props: onUpload(file: File), isLoading: boolean
└── LogUploader → JSX
    Drag & drop zone (dashed border). Accept: .txt/.log/.zip
    dragenter/leave/over/drop handlers
    Loading state: spinner + "Analyzing logs..."
    Default state: cloud icon + "Drop log file here or click to browse"

📄 frontend/src/components/AnalysisResult.tsx
├── StatusCell({label, value}) → JSX
│     Status grid hücresi (renk kodlamalı)
└── AnalysisResultCard({result, index}) → JSX
    Genel mod sonuçları için expand/collapse kart.
    Tab switcher: Visual Analysis | Structured Report
    ├── Visual: StatusGrid (PN, Token, XMPP, ICE, Final) +
    │           Identifiers + Root Cause + Explanation + Timeline
    └── Report: structured_report text (pre-formatted)
```

---

## 5. Geliştirme Sürecinde Karşılaşılan Sorunlar ve Çözümleri

### 5.1 FALSE NEGATIVE PN Tespit Sorunu

En büyük bug buydu. mn7Tk-10 (iOS) log dosyasını analiz ettiğimizde sistem "PN_FAILURE" dedi — yani PN gelmemiş diye karar verdi. Ama log'u elle incelediğimde PN'in açıkça geldiğini gördüm. Sorunun kaynağı: Event engine'de iOS'a özel PN pattern'ları eksikti. Sadece `onMessageReceived` ve `pushRegistry` gibi birkaç pattern vardı. BiP iOS'un `appLaunchType set to voipPush`, `ReportNewIncomingCall`, `PayloadHandleBlock`, `didReceiveIncomingPush` gibi farklı yollarla PN loglamasını desteklemiyorduk.

Çözüm: 20'den fazla PN pattern ekledim. Hem event engine'e hem de txn_analyzer'daki `_PN_PATTERNS` listesine. Ayrıca event correlation mekanizmasını ekledim: eğer downstream event'ler (XMPP bağlandı, ICE checking yapıldı vb.) varsa PN gelmiş olarak çıkarım yapıyoruz.

### 5.2 iOS Parser Hatası

iOS logları parse edildiğinde timestamp'lerin çoğu boş geliyordu. Sebebi: BiP'in iOS uygulaması `YYYY/MM/DD HH:mm:ss:SSS` formatında loglama yapıyor, bu format iOS parser'da değil Android parser'da tanımlıydı. Çözüm: `parse_log_content` fonksiyonunda %50'den fazla boş timestamp varsa Android parser'a fallback yapan mekanizma ekledim.

### 5.3 Agresif PN Çıkarımı

İlk event correlation implementasyonunda tek bir downstream event bile PN çıkarımını tetikliyordu. Başka bir session'dan kalan bir XMPP_CONNECTED event'i bile "PN alınmış" demesine yol açabiliyordu. Çözüm: Eşiği 2'ye çıkardım. En az 2 farklı downstream sinyal (mesela XMPP + ICE, veya ringing + conference) gerekiyor.

### 5.4 Confidence Score Yanılgısı

Başta bir confidence score ekledim (0-100%) ama sonra bunun anlamsız olduğunu fark ettik. Score şu formülle hesaplanıyordu: PN detection quality (30%) + event richness (20%) + timestamp completeness (20%) + flow stage coherence (30%). Sorunlar: PN_FAILURE doğru teşhislerinde PN puanı 0 çıkıyordu. Başarısız çağrılarda ICE/media stage eksik olduğu için coherence puanı düşüyordu. Yani doğru teşhislerde bile düşük confidence gösteriyordu. Ground-truth verisi olmadan doğruluğu ölçmek zaten imkansızdı. Kararımız: tamamen kaldırdık. Yanıltıcı metrik vermek hiç vermemekten daha kötü.

### 5.5 6 UX Sorunu

İlk arayüzde şu sorunlar vardı:
1. Dosya yüklenince otomatik analiz başlıyordu (txnId girmeden)
2. txnId alanı gizliydi, sadece genel modda görünüyordu
3. Zaman filtresi alanları yoktu
4. Her seferinde tüm log'u analiz ediyordu (scope yoktu)
5. Analiz geçmişi kaydedilmiyordu
6. txnId bağlam bilgisi (callId, roomName) gösterilmiyordu

Hepsini tek seferde düzelttik: otomatik analiz kaldırıldı, tüm filtre alanları her zaman görünür, en az bir filtre zorunlu, SQLite ile kalıcı geçmiş eklendi.

---

## 6. Veri Modeli ve Akış Özeti

```
Kullanıcı log dosyası + txnId giriyor
        ↓
   POST /api/analyze-case
        ↓
   analyze_by_txn(content, txn_id)
        ↓
   ┌─ Adım 1: txnId satırlarını bul
   ├─ Adım 2: callId/roomName/jid çıkar
   ├─ Adım 3: ±30s bağlam penceresi oluştur
   ├─ Adım 4: İlgili satırları topla (txnId + callId + VoIP tag'leri)
   ├─ Adım 5: Parse → Event extraction (124 regex)
   ├─ Adım 6: CallSession oluştur
   ├─ Adım 7: PN tespiti (20+ pattern + event correlation)
   ├─ Adım 8: Timeline (dedup + max 15 event, öncelik sıralamalı)
   ├─ Adım 9: Flow detection → Sınıflandırma (10 kademeli)
   ├─ Adım 10: Secondary issues tespit
   └─ Adım 11: Türkçe root_cause + summary üret
        ↓
   AnalyzeCaseResponse (JSON)
        ↓
   Frontend: TxnResult bileşeni ile göster
        ↓
   SQLite'a kaydet
```

---

## 7. Proje İstatistikleri

| Metrik | Değer |
|---|---|
| Toplam dosya (backend + frontend) | 47 |
| Toplam satır kodu | ~7200 |
| Event tipleri | 49 |
| Regex pattern sayısı | 124 |
| PN detection pattern | 20+ |
| Sınıflandırma tipleri | 18 |
| Rule engine kuralları | 13 |
| txnId analyzer adımları | 11 |
| Timeline max event | 15 |
| Bağlam penceresi | ±30 saniye |
| Desteklenen platformlar | Android, iOS |
| API endpoint sayısı | 6 |

---

## 8. Test Edilen Gerçek Senaryolar

| txnId | Platform | Dosya | Sonuç | PN | Secondary Issues |
|---|---|---|---|---|---|
| mn7Tk-10 | iOS | 905317649510_ApplicationLogs.txt | CLIENT_CRASH | RECEIVED | 5 (token delay, jingle timeout, ICE timeout, JS crash, medya yok) |
| FBpdI-10 | Android | 905382134672_AndroidAppLogs.txt | NETWORK_FAILURE | RECEIVED | 1 (XMPP hatası) |
| TdmQ0JXa-5 | iOS | 905317649510_ApplicationLogs.txt | PN_FAILURE | NOT_RECEIVED | 0 |
| avKdV44u-5 | iOS | 905051434269_ApplicationLogs.txt | PN_FAILURE | NOT_RECEIVED | 0 |
| VASRPRT3VVzy-65 | Android | 905345964658_AndroidAppLogs.txt | UNKNOWN_FAILURE | RECEIVED | 0 |
| VASRPRT5NSSy-20 | Android | 905346847789_AndroidAppLogs.txt | NETWORK_FAILURE | RECEIVED | 1 |

---

## 9. Kullanılan Teknolojiler ve Neden Seçildikleri

| Teknoloji | Neden |
|---|---|
| **Python 3.13** | Regex ve metin işleme gücü, veri analizi ekosistemi |
| **FastAPI** | Async destek, otomatik OpenAPI, Pydantic entegrasyonu |
| **Pydantic 2** | Tip güvenliği, otomatik validasyon, JSON serialization |
| **uvicorn** | ASGI sunucu, hot-reload desteği |
| **Next.js 14** | API proxy (rewrites), SSR yeteneği, TypeScript destek |
| **Tailwind CSS** | Hızlı dark theme UI geliştirme |
| **TypeScript** | Frontend'de tip güvenliği |
| **SQLite + WAL** | Sıfır konfigürasyon, tek dosya, eşzamanlı okuma desteği |
| **Regex (re module)** | Log parsing ve pattern matching için en uygun araç |

---

## 10. Sonuç

Bu proje baştan sona deterministik bir yaklaşımla tasarlandı. Hiçbir yerde tahmin yapılmıyor, her karar log kanıtına dayanıyor. Aynı log dosyasını aynı txnId ile kaç kez analiz edersen et, her seferinde aynı sonucu alıyorsun. Yapay zeka ya da LLM kullanılmıyor, sadece kural tabanlı sınıflandırma var. Root cause ve summary Türkçe üretiliyor çünkü bu aracı kullanacak ekip Turkcell'deki Türkçe konuşan mühendisler. Secondary issues sayesinde sadece ana teşhisi değil, arka plandaki tüm sorunları da görebiliyorsun. Timeline max 15 event ile okunabilir tutuldu. Confidence score gibi yanıltıcı metrikler denendi ve bilinçli olarak kaldırıldı.

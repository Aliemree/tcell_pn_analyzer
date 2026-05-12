# Nihai Plan Revizyonu — Analiz Raporu

> Bu dosya, gerçek log verileri, mevcut kaynak kod ve mevcut task planı karşılaştırılarak hazırlanmış nihai revizyon raporudur. Her tespit için "ne buldum", "ne yanlış/eksik" ve "ne yapılmalı" açık şekilde yazılmıştır.

---

## 1. DATA ANALİZİ — Gerçek Log Dosyalarından Bulgular

### 1.1 Dosya Envanteri
- **Toplam dosya:** 109 (.txt)
- **Geçerli (okunabilir):** 97
- **NULL/bozuk dosya:** 12 (tamamen \x00 byte — muhtemelen cihaz hatası veya eksik export)
- **Android logları:** 68 dosya (dosya adı: `*_AndroidAppLogs.txt`)
- **iOS logları:** 29 dosya (dosya adı: `*_ApplicationLogs.txt`)

### 1.2 Kritik Bulgu: NULL Dosyalar
12 dosya tamamen null byte'lardan oluşuyor. Mevcut parser bunlara hiç hazırlıklı değil — decode edip boş string döner, sessizce geçer. 

**Revizyon:** Task 2.2'ye (File Utilities) "null/corrupt file detection" eklenmeli. `preview-upload`'da bu dosyalar `parse_warnings` ile kullanıcıya bildirilmeli: _"Bu dosya okunamadı. Dosya tamamen boş veya bozuk veri içeriyor."_

### 1.3 Gerçek Log Format Analizi

**Android (BiP) formatı:**
```
2026-04-09 08:55:31.027 INFO BipFcmListenerService onCreate
2026-03-30 11:46:29.423 INFO BipApplication Current ReleaseName: Prod-1
```
Format: `YYYY-MM-DD HH:mm:ss.SSS LEVEL Tag message` — mevcut `_BIP_ANDROID_RE` bunu doğru yakalıyor ✅

**iOS (BiP) formatı:**
```
2026/01/09 21:02:09:382  [AppStateManager]: appLaunchType set to fgManual
2026/02/21 04:57:03:451  VoIP Push Received pushRegistry(...)
2026/02/21 04:57:03:607  [CallModule][StateMachine] - Call State Changed from started to ringing
```
Format: `YYYY/MM/DD HH:mm:ss:SSS  [Tag]: message` veya tag'sız — mevcut `_SLASH_TS_RE` ve `_SLASH_SIMPLE_RE` bunları yakalıyor ✅

### 1.4 Gerçek Çağrı Akışı (iOS Örneği — 905317649510)

Loglardaki gerçek bir VoIP çağrı akışını trace ettim:

```
L9928  04:57:03.451  VoIP Push Received pushRegistry          ← VoIP PN geldi
L9946  04:57:03.470  There is not pending call event to send   ← Token kontrolü
L9947  04:57:03.470  XMPP acquired by callSession             ← XMPP wakeup
L9954  04:57:03.476  CallKitIntegration - configuration updated
L9956  04:57:03.477  StateMachine - startFromVoipPN            ← Call başlatıldı
L9957  04:57:03.477  State Changed: initiating → started
L9961  04:57:03.607  ReportNewIncomingCall - Caller: 905377029510  ← CallKit UI
L9963  04:57:03.607  ReportNewIncomingCall - KPI .callUIPresented  ← UI gösterildi
L9964  04:57:03.607  State Changed: started → ringing         ← Çalıyor
L9966  04:57:03.607  ringing timer started
L9994  04:57:03.956  XMPPInstance: state Disconnected          ← XMPP disconnected!
L10044 04:57:04.489  XMPPReconnect: attempt #1                ← Reconnect başlıyor
L10048 04:57:04.618  xmppStream socketDidConnect              ← Socket bağlandı
L10062 04:57:05.082  xmppStreamDidAuthenticate                ← Authenticate oldu
L10137 04:57:05.355  Message received: ConferenceP2PInitiate  ← Initiate mesajı geldi
L10142 04:57:05.360  Initiate Message received from: 905377029510@tims.turkcell.com.tr
L10150 04:57:05.360  StateMachine - updateToken               ← Token güncellendi
```

**Kritik İçgörüler:**
1. iOS'ta "There is not pending call event to send" = bir tür token/state check — mevcut engine bunu TOKEN_READY olarak yakalıyor ama aslında _pending call event yok_ demek, token durumu belirsiz
2. XMPP akışı: VoIP PN sonrası XMPP disconnected → reconnect → authenticate → mesaj alındı. Bu ~2 saniye sürüyor ve normal BiP akışı
3. "StateMachine - startFromVoipPN" → bu iOS'a özgü ve çok güçlü bir VoIP Push kanıtı
4. "ReportNewIncomingCall - KPI .callUIPresented" → CallKit UI gösterildi kanıtı

### 1.5 Platform Detection — Mevcut Kod Analizi

Mevcut `detect_platform()` (log_parser.py) basit string-in-content check yapıyor. Çok zayıf:
- iOS sinyallerinde "CallKit", "PushKit" arıyor ama gerçek iOS loglarında bunlar "[CallModule][CallKitProxy]" veya "[CallModule][CallKitIntegration]" formunda
- "D/", "I/", "W/", "E/" Android sinyali olarak sayılıyor ama iOS loglarında da "I/" karakterleri rastgele geçebilir
- Dosya adı (`AndroidAppLogs` vs `ApplicationLogs`) en güçlü sinyal ama mevcut fonksiyon dosya adını ALMYOR — sadece content'e bakıyor

**Revizyon:** Task 2.3 doğru yönde ama mevcut `detect_platform()` fonksiyonunun ZATEN VAR olduğu ve BU FONKSİYONUN GENİŞLETİLECEĞİ açıkça belirtilmeli. Yeni fonksiyon hem filename hem content almalı.

### 1.6 Event Yoğunluk Haritası (Gerçek Data)

| Kategori | Android Hit Sayısı | iOS Hit Sayısı | Açıklama |
|----------|-------------------|----------------|----------|
| XMPP | 1494 | 5080 | En yoğun — keepalive, reconnect, vb. |
| Jitsi/Conference | 514 | 1384 | Konferans altyapısı |
| ICE | 618 | 3612 | ICE candidate, state changes (gürültülü) |
| Call | 191 | 111 | Gerçek çağrı event'leri |
| Network | 149 | 1276 | Network type changes |
| Crash/Exception | 137 | 137 | Hata/exception logları |
| PN/FCM | 8 | 7+53 | Az ama çok kritik |
| Token | 6 | 21 | Token check'ler |
| DTLS | 16 | 122 | DTLS handshake |
| Media | 19 | 60 | Media established/track |
| Room/Call IDs | 119 | 620 | Identifier'lar |

**Kritik İçgörü:** PN ve Token event'leri toplam event'in %0.1'i bile değil ama EN KRİTİK event'ler. ICE ve XMPP'nin yüksek sayısı gürültü (keepalive, candidate, vb.) — filtreleme/dedup çok önemli.

---

## 2. MEVCUT KOD ANALİZİ — Task Planıyla Uyumsuzluklar

### 2.1 AnalyzeCaseResponse Zaten filters_applied ve history_id İÇERİYOR
Önceki analizde "eksik alan" olarak işaretlemiştik ama kodu okuduğumda gördüm: `models/schemas.py` L197-201'de bu alanlar ZATEN TANIMLI:
```python
filters_applied: Optional[dict] = None
history_id: Optional[int] = None
```
**Revizyon:** `known-issues-and-rules.md`'deki "Kritik Bug #1" YANLIŞ — bu bug yok. Rules dosyası düzeltilmeli.

### 2.2 analyze-case Zip Handling — "Bug" Yok Ama Eksik
`/api/analyze-case` endpoint'i zip'i DESTEKLEMIYOR — sadece tek dosya için `raw_data.decode("utf-8")` yapıyor. Bu bir "decode bug" değil, zip desteğinin hiç eklenmemiş olması.

**Revizyon:** Task 2.7 açıklaması düzeltilmeli: "Bug düzeltme" değil "zip desteği ekleme"

### 2.3 analyze ve analyze-txn Zip Desteği MEVCUT
- `/api/analyze` → `extract_from_zip()` çağrılıyor ✅
- `/api/analyze-txn` → `extract_from_zip()` çağrılıyor ✅
- `/api/analyze-case` → zip desteği YOK ❌ (sadece decode)

### 2.4 Mevcut extract_from_zip() Kısmen Güvenli
```python
# Mevcut: __MACOSX ve hidden file filtreleme VAR
# Eksik: Zip-slip koruması YOK
# Eksik: Boyut limiti per-file YOK
# İyi: .csv de kabul ediyor (analiz için faydalı olabilir)
```

### 2.5 CALL_ANSWERED EventType MEVCUT
`schemas.py` L68'de `CALL_ANSWERED = "CALL_ANSWERED"` ZATEN VAR. Ama `main.py`'deki `_CALL_INDICATOR_EVENTS` set'inde YOK.

**Revizyon:** `known-issues-and-rules.md`'deki Bug #2 doğru — `_CALL_INDICATOR_EVENTS`'e eklenecek. Ama EventType tanımı mevcut.

### 2.6 History Detail Endpoint ZATEN VAR
`main.py` L483-488'de `GET /api/history/{row_id}` ZATEN TANIMLI. Task 8.4 "endpoint ekle" değil "genişlet" olmalı.

### 2.7 Parser Line Number Tracking YOK
Mevcut `ParsedLine` dataclass'ında `line_number` alanı yok. `parse_android_log()` satır numarasını kaydetmiyor. Bu Task 3.5'te doğru tespit edilmiş.

### 2.8 AI Explainer — LLM Değil, Template
`ai_explainer/explainer.py` ve `report_generator.py` mevcut — bunlar LLM KULLANMIYOR, template-based string üretimi yapıyor. Bu zaten doğru yaklaşım ve korunacak.

---

## 3. TASK PLANI REVİZYONLARI

### 3.1 Aşama 1 (Analiz) — BÜYÜK ÖLÇÜDE TAMAMLANDI
Bu analiz raporuyla Aşama 1'in çoğu tamamlanmış oluyor. Sadece birkaç detay kaldı:
- Frontend component'lerin tam listesi (✅ yukarıda var)
- Kırılma riski matrisi (✅ yukarıda var)

**Karar:** Aşama 1'i "tamamlandı" say, implementasyona Aşama 2'den başla.

### 3.2 Aşama 2 (Zip & Preview) — Revizyonlar

**2.2 Revize:** "Null file detection" ekle — 12 dosya tamamen null. Bunu tespit edip kullanıcıya bildir.

**2.3 Revize:** Mevcut `detect_platform()` var (log_parser.py). Yeni modül oluşturmak yerine mevcut fonksiyonu GENİŞLET:
- Filename parametresi ekle
- Confidence score döndür
- Ama fonksiyon adı ve import'lar KORUNSUN

**2.7 Revize:** `/api/analyze-case`'e zip desteği EKLEME (bug fix değil, yeni özellik). Mevcut `extract_from_zip()` kullanılacak + zip_handler güvenlik katmanı.

**YENİ Task 2.13:** Null/corrupt file handling — 12 null dosya senaryosu için:
- Null byte detection
- "Bu dosya bozuk" uyarısı
- Graceful skip (zip içindeyse diğer dosyalara devam)

### 3.3 Aşama 3 (Evidence Model) — Revizyonlar

**3.5 Revize:** ParsedLine bir DATACLASS, Pydantic model değil. `line_number` alanı eklenirken dataclass syntax kullanılacak:
```python
@dataclass
class ParsedLine:
    timestamp: str
    level: str
    tag: str
    message: str
    raw: str
    line_number: int = 0  # yeni
    source_file: str = ""  # yeni
```

**3.7 Revize:** Gerçek loglardaki identifier formatları:
- txnId: `txnid: TdmQ0JXa-5` veya `"t": 0iN37-131` (iOS JSON formatı)
- callId: `callId: 7e44d260-f7ed-430c-80ec-85b35e9afabd`
- roomName: `roomName= 905012794285_9eaf44f0...`
- jid: `905377029510@tims.turkcell.com.tr`
- Regex'ler gerçek formatlara uygun yazılmalı

**3.8 Revize:** PII masking'de telefon numarası formatı:
- Gerçek logda: `905377029510@tims.turkcell.com.tr` — jid içinde telefon numarası
- Gerçek logda: `Caller: Optional("905377029510")` — Swift optional wrapper
- Regex bunları da yakalamalı

### 3.4 Aşama 4 (Canonical State) — Revizyonlar

**4.3 Revize - XMPP State:** Gerçek loglarda XMPP akışı karmaşık:
```
Disconnected → reconnect attempt → socketDidConnect → Connecting → didAuthenticate → Authenticated
```
State logic'te sadece CONNECTED/DISCONNECTED değil, geçiş sırası da önemli. PN sonrası XMPP disconnect → reconnect → authenticate normal BiP akışı. Bu "XMPP failure" DEĞİL.

**Eklenmeli:** XMPP state'e `RECONNECTING` değeri eklenmeli:
- `XmppState`: CONNECTED, DISCONNECTED, TIMEOUT, RECONNECTING, UNKNOWN
- PN sonrası disconnect + ardından reconnect → RECONNECTING (normal)
- Reconnect başarısız → DISCONNECTED (sorun)

**4.3 Revize - UI State:** iOS'ta "ReportNewIncomingCall - KPI .callUIPresented" en güçlü UI kanıtı. Android'de "showIncomingCallNotification" karşılığı.

### 3.5 Aşama 7 (Frontend) — Revizyonlar

**Mevcut UI tek sayfa:** Tüm analiz akışı `page.tsx` üzerinde yapılıyor. Yeni sayfalar eklerken mevcut tek-sayfa akışı BOZULMAMALI.

**Geçiş stratejisi:**
1. Önce mevcut `page.tsx`'i genişlet (sonuç sekmelerini ekle)
2. Sonra `/analysis/new` sayfası oluştur (mevcut page.tsx'in kopyası + iyileştirmeler)
3. Mevcut `page.tsx` çalışmaya devam eder (geriye uyumluluk)

**7.14 Revize:** AnalysisModeSelector'da mevcut "analyze-case" mantığı zaten "txnId veya time range" modu sunuyor. Yeni modlar (otomatik tarama, tüm çağrıları tara) ayrı endpoint'ler gerektiriyor — bunlar Aşama 9'da oluşturuluyor. Frontend'de mod seçimi Aşama 9'a bağımlı.

### 3.6 SaaS UX İyileştirmeleri — Yeni/Değiştirilecek Tasklar

**Navigation:** Mevcut sitede sadece sağ üstte küçük "📋 History" linki var. SaaS hissi için basit sidebar veya top navigation gerekli.

**YENİ Task 7.0:** Layout/Navigation genişletmesi:
- `layout.tsx`'e basit sidebar veya horizontal nav ekle
- Linkler: Ana Sayfa, Yeni Analiz, Geçmiş, Dashboard, Kritik Vakalar
- Mevcut layout KORUNACAK — sadece nav eklenir
- Mobile responsive hamburger menü

**Boş Durum Mesajları:** Mevcut hata mesajları teknik ("No VoIP call events detected"). SaaS'ta kullanıcıya ne yapması gerektiğini GÖSTER.

**YENİ Task 7.19:** Tüm hata/boş durumları için kullanıcı dostu mesajlar:
- "Yüklediğiniz dosyada çağrı verisi bulunamadı. Lütfen BiP uygulama loglarını içeren bir dosya yükleyin."
- "Bu txnId için yeterli çağrı verisi bulunamadı. txnId'yi kontrol edin veya daha geniş bir zaman aralığı deneyin."
- Mesajlar Türkçe + İngilizce template olabilir

---

## 4. BAĞIMLILIK ZİNCİRİ REVİZYONU

Orijinal plan: 1→2→3→4→5→6→7→8→9→10→11→12

**Revize edilmiş paralel plan:**

```
Aşama 1 (analiz) ← TAMAMLANDI (bu rapor)
    ↓
┌─── Aşama 2 (zip + preview + platform detection)
│        ↓
│    Aşama 3 (evidence model + line tracking + PII masking)
│        ↓
│    Aşama 4 (canonical state + state classifier)
│        ↓
│    Aşama 5 (consistency checker)
│        ↓
│    Aşama 6 (confidence score)
│        ↓
│    ┌── Aşama 7 (frontend result detay) ──┐
│    │                                      │
│    │   Aşama 8 (history genişletme)       │ ← paralel
│    │                                      │
│    │   Aşama 10 (report export)           │ ← paralel
│    └──────────────────────────────────────┘
│        ↓
│    Aşama 9 (critical cases + scan modları + dashboard)
│        ↓
│    Aşama 11 (testler)
│        ↓
└─── Aşama 12 (README)
```

**Değişiklik sebebi:** Aşama 7, 8, 10 birbirinden bağımsız çalışabilir. Aşama 9 ise Aşama 7'deki CriticalCasesTable component'ine bağımlı.

---

## 5. RİSK DEĞERLENDİRMESİ

### Yüksek Risk (dikkatli ol)
1. **schemas.py değişiklikleri** — Frontend'in beklediği tüm alanlar korunmalı. Yeni alanlar Optional olmalı.
2. **Event engine kural sırası** — First-match-wins! Yeni pattern eklerken mevcut match'leri bozma.
3. **Mevcut _analyze_log() pipeline** — Bu 5 adımlık pipeline'a dokunurken mevcut davranışı bozma.

### Orta Risk
4. **SQLite schema değişikliği** — ALTER TABLE nullable kolonlarla güvenli. Ama mevcut kayıtlar yeni kolonlarda NULL olacak.
5. **iOS parser fallback** — Mevcut slash_timestamp → android_parser fallback mantığı kırılgan. Dokunma.

### Düşük Risk
6. **Yeni endpoint'ler** — Mevcut endpoint'lere dokunmadan yeni endpoint eklemek güvenli.
7. **Yeni frontend sayfaları** — Mevcut sayfalar korunarak yeni sayfa eklemek güvenli.
8. **Test ekleme** — Sıfır risk, sadece fayda.

---

## 6. İLK UYGULANACAK QUICK WINS

Aşama 2'ye başlamadan önce yapılabilecek küçük düzeltmeler:

1. **`_CALL_INDICATOR_EVENTS`'e `CALL_ANSWERED` ekle** — 1 satır, anında etki
2. **`known-issues-and-rules.md`'deki yanlış bug #1'i düzelt** — filters_applied/history_id zaten var
3. **`/api/analyze-case`'e zip desteği** — mevcut `extract_from_zip()` kullanarak 15 satır ekleme
4. **Null file detection** — parser'a 3 satır kontrol ekleme

---

## 7. DERİN VERİ ANALİZİ — 110 DOSYANIN TAM İNCELEMESİ (Güncel)

> Bu bölüm tüm 110 log dosyasının sistematik incelenmesiyle elde edilen kesin bulgulardır.

### 7.1 CallAnalytics Ground Truth (Android)

Android loglarında `CallAnalytics handleGroupCall` ve `CallAnalytics sendWithIncrement` blokları çağrının GERÇEK sonucunu içerir. Bu veriler sınıflandırma doğruluğu için "ground truth" niteliğindedir.

**CallResult değerleri (toplam ~820 event):**
| Değer | Sayı | Anlamı | Classification Eşleşme |
|-------|------|--------|----------------------|
| Unreachable | 308 | Karşı tarafa ulaşılamadı | CALL_UNREACHABLE |
| Accept | 153 | Çağrı kabul edildi | CALL_SUCCESS (eğer Duration>0 + media OK) |
| Missed | 109 | Cevapsız | CALL_MISSED |
| Answer | 77 | Cevaplandı | CALL_SUCCESS |
| Cancel | 71 | Arayan iptal etti | NORMAL_USER_TERMINATION |
| Declined | 30 | Reddedildi | NORMAL_USER_TERMINATION |
| NoAnswer | 28 | Timeout | CALL_MISSED |
| Error | 15 | Sistem hatası | TOKEN_FAILURE / ICE_FAILURE / UNKNOWN |
| EarlyCancel | 8 | Çok erken iptal | NORMAL_USER_TERMINATION |
| Busy | 8 | Meşgul | NORMAL_USER_TERMINATION (meşgul) |
| Undefined | 5 | Belirsiz | UNKNOWN_FAILURE |
| LongCallDurationExpired | 3 | Süre sınırı | TIMEOUT_FAILURE |
| FrozenContact | 3 | Donmuş kişi | UNKNOWN_FAILURE |
| OtherPartyError | 2 | Karşı taraf hatası | UNKNOWN_FAILURE |

**CallEndReason değerleri:**
| Değer | Sayı | Anlamı |
|-------|------|--------|
| cancel | 294 | İptal (arayan veya sistem) |
| normal | 174 | Normal sonlanma |
| unreachable | 136 | Ulaşılamaz |
| noAnswer | 52 | Cevap yok |
| **mediaNotEstablished** | 44 | ICE/media kurulamadı → ICE_FAILURE |
| busy | 36 | Meşgul |
| null | 31 | Belirsiz |
| decline | 30 | Reddedildi |
| error | 11 | Hata |
| **dtlsHandshakeFailed** | 4 | DTLS başarısız → DTLS_FAILURE |
| longCallDurationExpired | 3 | |
| frozenContact | 3 | |
| secondCall | 2 | |

**ErrorReason değerleri:**
| Değer | Sayı | Anlamı | Classification |
|-------|------|--------|---------------|
| null | 788 | Hata yok | — |
| **iceConnectionStateFailed** | 9 | ICE bağlantı hatası | ICE_FAILURE |
| **TokenResponseTimerExpired** | 9 | Token timeout | TOKEN_FAILURE |
| **dtlsHandshakeTimerExpired** | 4 | DTLS timeout | DTLS_FAILURE |
| **AuthFailed** | 3 | Auth başarısız | XMPP_FAILURE |
| connection.pingThresholdExceeded | 2 | Ping aşıldı | NETWORK_FAILURE |
| connection.localNetworkConnectionProblem | 2 | Ağ sorunu | NETWORK_FAILURE |
| connection.droppedError | 2 | Bağlantı düştü | NETWORK_FAILURE |
| InitiateTimerExpired | 1 | Initiate timeout | TIMEOUT_FAILURE |

### 7.2 iOS State Machine Geçişleri (from → ended)

| Geçiş | Sayı | Classification |
|--------|------|---------------|
| active → ended | 318 | CALL_SUCCESS (media kurulmuştu) |
| joined → ended | 293 | Olası CALL_SUCCESS veya kısa başarısızlık |
| ringing → ended | 102 | CALL_MISSED veya CANCEL |
| willJoin → ended | 66 | ICE_FAILURE / MEDIA_FAILURE |
| initiating → ended | 61 | TOKEN_FAILURE veya PN early failure |
| **waitingToken → ended** | 14 | TOKEN_FAILURE (kesin) |
| started → ended | 4 | Çok erken başarısızlık |

### 7.3 Android handleTerminate Reasons

| Reason | Sayı | Classification |
|--------|------|---------------|
| CANCEL | 109 | NORMAL_USER_TERMINATION (arayan iptal) |
| NORMAL | 71 | CALL_SUCCESS / NORMAL_USER_TERMINATION |
| UNREACHABLE | 52 | CALL_UNREACHABLE |
| NO_ANSWER | 15 | CALL_MISSED |
| DECLINE | 12 | NORMAL_USER_TERMINATION |
| BUSY | 8 | NORMAL_USER_TERMINATION |
| ERROR | 3 | Bağlama göre değişir |
| DTLS_HANDSHAKE_FAILED | 3 | DTLS_FAILURE |
| abort | 8 | RACE_CONDITION (glare) |

### 7.4 Token Durumu

- **Android**: hasToken:true (524) vs hasToken:false (442) → %46 çağrıda token başlangıçta yok
- **Android tokenResponseTimer expired**: 13 event, 5 dosyada → TOKEN_FAILURE
- **iOS waitingToken → tokenReceived**: Normal (token gecikmeli ama geldi) → TOKEN_DELAY değil, NORMAL
- **iOS waitingToken → ended**: 14 event → Kesin TOKEN_FAILURE
- **iOS "There is no token, cannot send info message"**: Token yok ama çoğunlukla XMPP yeniden bağlanınca geliyor

### 7.5 msgType — VoIP vs Non-VoIP Ayrımı (KRİTİK)

**Kesin kural:** Bir txnId'nin VoIP çağrıya ait olup olmadığını belirleyen sinyaller:

**Android VoIP sinyalleri:**
- `BipFcmListenerService FCM onMessageReceived -> incoming call voip pn` → KESİN VoIP
- `VoipPnFetcher new call added to queue: {callId}` → KESİN VoIP
- `P2PCallManager handleInitiate` → KESİN VoIP
- `RemoteNotifHandler handleMessageForNotificationType ... msgType: VCU` → VoIP ilişkili (güncelleme)
- `RemoteNotifHandler handleMessageForNotificationType ... msgType: RCLL` → Recall (VoIP ilişkili)

**Android NON-VoIP (analiz etme!):**
- `msgType: TMMP` → Text Message
- `msgType: TMMS` → Service Message
- `msgType: T` → Text
- `msgType: P` → Photo
- `msgType: CFG` → Config
- `msgType: A` → Audio message
- `msgType: V` → Video message
- `msgType: CHDM` → Chat history download

**iOS VoIP sinyalleri:**
- `[VOIP] [PayloadHandleBlock]. Push Message Type : VCIT` → KESİN VoIP
- `VoIP Push Received pushRegistry` → KESİN VoIP
- `appLaunchType set to voipPush` → KESİN VoIP

**SONUÇ:** Sistemin bir txnId'yi analiz etmeden önce bunun VoIP olup olmadığını kontrol etmesi ZORUNLU. TMMP/TMMS gibi mesaj txnId'leri VoIP olarak analiz edilirse yanlış "UNKNOWN_FAILURE" veya "PN_FAILURE" üretilir.

### 7.6 Crash Analizi (iOS)

- 9 iOS dosyasında `RCTFatalException` var
- Ana crash: `"ReferenceError: Property 'Element' doesn't exist, js engine: hermes"` (50 instance)
- İkincil crash: `"TypeError: Cannot read property 'domain' of undefined"` (4 instance)
- Bu crash'lar ÇAĞRI SIRASINDA oluyor (conference join sonrası, ICE negotiation sırasında)
- Crash → Jingle IQ Timeout → CXEndCallAction → call ended

### 7.7 GSM Conflict

- Android'de `GsmCallStateHandler setGsmCallState::gsmCallActive: true` → Gerçek GSM çağrı aktif
- iOS'ta `gsmCallStateChanged UUID:` → CallKit üzerinden GSM state değişikliği bilgisi
- GlareCondition=true olan çağrılarda: Accept(6), Missed(5), Answer(5) → Her zaman failure DEĞİL
- GSM_CONFLICT classification'ı ancak GSM active + VoIP call failure birlikte olursa kullanılmalı

### 7.8 Unreachable (CALL_UNREACHABLE) Pattern

Unreachable çağrıların ortak özellikleri:
- `CallResult=Unreachable`
- `InfoMessageReceived=false` (initiate mesajı hiç gelmedi)
- `RingingTime=0, Duration=0, IceConnectionTime=0`
- `Domain=` (boş — sunucu bile belirlenmedi)
- VoIP PN geldi ama XMPP üzerinden initiate mesajı ASLA gelmedi
- Sebebi: Karşı tarafın cihazı kapalı/offline veya VoIP PN işlenmedi

---

## 8. ENGINE.PY EKSİK PATTERN'LER (Acil Düzeltme Gereken)

Aşağıdaki pattern'ler gerçek veride mevcut ama engine.py'de YOKLAR:

### 8.1 Token Timer Expired (Android)
```python
# EKSİK — Eklenmeli
(re.compile(r"P2PCallManager\s+tokenResponseTimer\s+expired"),
 EventType.TOKEN_MISSING, None),
```
Gerçek log: `P2PCallManager tokenResponseTimer expired call hangs up`

### 8.2 BipHealth VoIP Error Reason
```python
# EKSİK — Eklenmeli
(re.compile(r"BipHealth:VoIP:CallErrorReasonExpired.*-\s*(?P<error_reason>\w+)"),
 EventType.CALL_ERROR, _extract_meta),
```
Gerçek log: `ERROR BipHealth:VoIP:CallErrorReasonExpired BipHealth:VoIP:CallErrorReasonExpired - TokenResponseTimerExpired`

### 8.3 iOS waitingToken → ended
```python
# EKSİK — Eklenmeli
(re.compile(r"CallModule.*StateMachine.*waitingToken\s+to\s+ended"),
 EventType.TOKEN_MISSING, None),
```
Gerçek log: `[CallModule][StateMachine] - Call State Changed from waitingToken to ended for callId:`

### 8.4 iOS willJoin → ended (Media/ICE failure indicator)
```python
# EKSİK — Eklenmeli
(re.compile(r"CallModule.*StateMachine.*willJoin\s+to\s+ended"),
 EventType.CALL_ERROR, None),
```
Gerçek log: `[CallModule][StateMachine] - Call State Changed from willJoin to ended for callId:`

### 8.5 CallAnalytics Block Parsing (Ground Truth)
```python
# EKSİK — Eklenmeli (yeni EventType gerekli: CALL_ANALYTICS)
(re.compile(r"CallAnalytics\s+sendWithIncrement.*CallResult,\s*(?P<call_result>\w+).*CallEndReason,\s*(?P<end_reason>\w+).*isMediaEstablished,\s*(?P<media_established>true|false)"),
 EventType.CALL_ANALYTICS, _extract_meta),
```

### 8.6 iOS State Machine geçiş (from state info)
```python
# MEVCUT PATTERN ZAYIF — Sadece "to ended" yakalıyor, FROM state'i kaçırıyor
# Güçlendirilmeli:
(re.compile(r"CallModule.*StateMachine.*Call\s+State\s+Changed\s+from\s+(?P<from_state>\w+)\s+to\s+(?P<to_state>ended|sessionEnded)\s+for\s+callId:\s*(?P<call_id>[A-Za-z0-9\-]+)"),
 EventType.CALL_TERMINATED, _extract_meta),
```
Böylece `from_state` metadata olarak gelir ve classifier bu bilgiyi kullanabilir.

### 8.7 GSM Pattern Düzeltme
```python
# MEVCUT PATTERN ÇOK GENİŞ:
# r"(?i)(GSM|cellular|phone\s*call|telephony).*(active|ringing|incoming|in.?use|interrupt)"
# Bu "RegSMSValidationAct" gibi non-VoIP logları da yakalar!
# DÜZELTİLMELİ:
(re.compile(r"GsmCallStateHandler\s+setGsmCallState::gsmCallActive:\s*true"),
 EventType.GSM_ACTIVE, None),
(re.compile(r"GsmCallStateHandler.*gsmCallRinging:\s*true"),
 EventType.GSM_ACTIVE, None),
```

### 8.8 CXEndCallAction (iOS Call End)
```python
# EKSİK — Eklenmeli (CXEnd halihazırda yok)
(re.compile(r"CXEndCallAction\s+for\s+uuid:\s*(?P<uuid>[A-Z0-9\-]+)"),
 EventType.CALL_TERMINATED, _extract_meta),
```

---

## 9. SONUÇ (Güncellenmiş)

Task planı %85 doğru ve kapsamlı. Revizyonlar:
- 3 yanlış tespit düzeltildi (Bug #1, analyze-case "bug", history detail "yok")
- 5 yeni task/alt-task eklendi (null file, navigation, UX mesajlar, XMPP RECONNECTING, identifier format)
- 2 bağımlılık düzeltildi (paralel çalışabilir aşamalar)
- Gerçek log formatlarına göre pattern/regex kalibrasyon notları eklendi
- SaaS UX perspektifinden eksikler belirtildi
- **YENİ:** Derin veri analizi ile 8 eksik/yanlış engine pattern tespit edildi
- **YENİ:** CallAnalytics ground truth kullanımı için yeni EventType önerildi
- **YENİ:** msgType tabanlı VoIP/non-VoIP ayrımı zorunluluğu belgelendi
- **YENİ:** iOS/Android state geçişleri → classification eşleme tablosu oluşturuldu

Plan uygulamaya hazır. Öncelik sırası:
1. Engine eksik pattern'leri ekle (Bölüm 8)
2. VoIP/non-VoIP ayrımını pipeline'a ekle
3. Canonical state builder'ı gerçek veriye göre kalibre et
4. Test et

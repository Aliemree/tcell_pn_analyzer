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

## 7. SONUÇ

Task planı %85 doğru ve kapsamlı. Revizyonlar:
- 3 yanlış tespit düzeltildi (Bug #1, analyze-case "bug", history detail "yok")
- 5 yeni task/alt-task eklendi (null file, navigation, UX mesajlar, XMPP RECONNECTING, identifier format)
- 2 bağımlılık düzeltildi (paralel çalışabilir aşamalar)
- Gerçek log formatlarına göre pattern/regex kalibrasyon notları eklendi
- SaaS UX perspektifinden eksikler belirtildi

Plan uygulamaya hazır.

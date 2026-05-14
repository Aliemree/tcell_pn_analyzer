# NP_AI — VoIP Log Analysis System

Turkcell BiP mobil uygulaması için **Push Notification (PN)**, **XMPP sinyalleşme** ve **WebRTC medya** çağrı akışı teşhis platformu.

Android ve iOS ham log dosyalarını analiz ederek çağrı hatalarının kök nedenini belirler.

---

## Ne Yapar?

Yüklenen ham mobil logları analiz ederek şu soruları cevaplar:

| Soru | Tespit Edilen Olay |
|---|---|
| Push Notification ulaştı mı? | `PN_RECEIVED` / `PN_FAILURE` (20+ pattern) |
| Uygulama uyandı mı? | `APP_WAKE` / `APP_LAUNCH` |
| Token hazır mıydı? | `TOKEN_READY` / `TOKEN_MISSING` / `TOKEN_DELAY` |
| XMPP bağlantısı kuruldu mu? | `XMPP_CONNECTED` / `XMPP_ERROR` / `XMPP_TIMEOUT` |
| Çağrı cevaplanıp konferansa katılım oldu mu? | `CALL_ANSWERED` / `CONFERENCE_JOINED` |
| ICE bağlantısı başarılı mı? | `ICE_CONNECTED` / `ICE_FAILED` / `ICE_TIMEOUT` |
| Medya aktı mı? | `MEDIA_ESTABLISHED` / `P2P_ESTABLISHED` |
| İstemci tarafı çökme var mı? | `JS_CRASH` / `JINGLE_TIMEOUT` |
| Çağrı neden bitti? | `CALL_TERMINATED` + reason |
| Kim aradı, kim arandı? | **Client A / Client B** MSISDN + yön |

Sonuç olarak **deterministik root cause analizi** üretir — tahmin yapmaz, sadece log kanıtı kullanır.

---

## Temel Özellikler

- **txnId-driven analiz** — Belirli bir txnId etrafında ±30s bağlam penceresi ile odaklanmış analiz
- **3-adımlı UI akışı** — Dosya Yükle → Yapılandır (TxnID seç) → Sonuçlar
- **Otomatik TxnID tespiti** — iOS VCIT payload + Android VoipPnFetcher'dan VoIP txnId'leri otomatik çıkarır
- **Call ID & Room Name çıkarma** — iOS `"cid"` JSON + Android `callId:` formatları + context taraması
- **Client A/B tespiti** — Log sahibi (B) + karşı taraf (A) MSISDN'leri ve çağrı yönü (incoming/outgoing)
- **49 event tipi** tanıma (Android + iOS)
- **124 regex pattern** ile VoIP event çıkarma
- **18 sınıflandırma** tipi (CLIENT_CRASH, MEDIA_FAILURE, TOKEN_DELAY, vb.)
- **20+ PN detection pattern** (FCM, APNs, PushKit, CallKit)
- **Event correlation** — PN alınmadıysa bile 2+ downstream sinyalden çıkarım
- **Secondary issues** — Ana teşhisin yanında tüm ek sorunları listeler
- **Timeline** — Kronolojik olay akışı, max 15 önemli event (öncelik sıralamalı)
- **Türkçe çıktı** — Root cause ve summary Türkçe
- **SQLite** ile analiz geçmişi kalıcı depolama
- **Dark theme** Next.js frontend

---

## Proje Yapısı

```
NP_AI/
├── backend/                        # FastAPI backend (Python 3.13)
│   ├── main.py                     # API entry point, endpoint tanımları
│   ├── requirements.txt            # Python bağımlılıkları
│   ├── models/
│   │   └── schemas.py              # Pydantic modeller, EventType (49), Classification (18)
│   ├── parser/
│   │   ├── android_parser.py       # Android log parser (4 format)
│   │   ├── ios_parser.py           # iOS log parser
│   │   └── log_parser.py           # Platform algılama, ZIP extract, fallback logic
│   ├── event_engine/
│   │   ├── engine.py               # 124 regex pattern ile VoIP event extraction
│   │   └── time_filter.py          # Zaman aralığı filtreleme
│   ├── txn_analyzer/
│   │   └── analyzer.py             # txnId-driven analiz motoru
│   │                                 # (identifier extraction, PN tespiti, flow detection,
│   │                                 #  classification, secondary issues, timeline, summary)
│   ├── sessionizer/
│   │   └── sessionizer.py          # call_id / room / time-clustering ile session gruplama
│   ├── timeline/
│   │   └── builder.py              # Kronolojik timeline + delta_ms hesaplama
│   ├── rule_engine/
│   │   └── rules.py                # 13-kural sınıflandırma motoru (fallback)
│   ├── ai_explainer/
│   │   ├── explainer.py            # Doğal dil açıklama üretici
│   │   └── report_generator.py     # Yapılandırılmış rapor üretici
│   └── storage/
│       └── db.py                   # SQLite kalıcı depolama (WAL mode)
│
├── frontend/                       # Next.js 14 frontend (TypeScript + Tailwind)
│   ├── src/
│   │   ├── app/
│   │   │   ├── page.tsx            # 3-step: upload → configure → results
│   │   │   └── globals.css         # Dark theme
│   │   ├── components/
│   │   │   ├── TxnResult.tsx       # TxnID analiz sonuçları
│   │   │   │                         # (Call ID, Room, Duration, Direction, Client A/B,
│   │   │   │                         #  Flow Grid, PN Status, Root Cause, Timeline)
│   │   │   ├── UploadPreviewCard.tsx  # Yapılandır adımı — TxnID seçimi
│   │   │   ├── AnalysisResult.tsx  # Zaman aralığı analiz sonuç kartı
│   │   │   ├── CallTimeline.tsx    # Görsel timeline bileşeni
│   │   │   ├── ClassificationBadge.tsx  # Renkli sınıflandırma badge'i
│   │   │   ├── LogUploader.tsx     # Drag & drop dosya yükleme
│   │   │   └── Navbar.tsx          # Üst navigasyon
│   │   └── lib/
│   │       └── api.ts              # Backend API client, TypeScript interface'ler
│   ├── next.config.js              # API proxy → localhost:8000
│   └── package.json
│
├── data/                           # Gerçek BiP log dosyaları (gitignore'da)
├── test_log/                       # Test log dosyaları (ZIP)
├── examples/                       # Örnek test logları
└── .gitignore
```

---

## Kurulum & Çalıştırma

### Gereksinimler

| Araç | Min. Versiyon |
|---|---|
| Python | 3.13+ |
| Node.js | 18+ |
| npm | 9+ |

### 1. Backend

```bash
cd NP_AI
python3.13 -m venv venv
source venv/bin/activate
pip install -r backend/requirements.txt
cd backend && uvicorn main:app --reload --port 8000
```

### 2. Frontend

```bash
cd NP_AI/frontend
npm install
npm run dev
```

**Tarayıcı:** http://localhost:3000

---

## Kullanım Akışı

```
1. Dosya Yükle     →  .txt / .log / .zip sürükle-bırak
2. Yapılandır      →  Sistem VoIP TxnID'leri otomatik tespit eder
                       Kullanıcı analiz edeceği TxnID'yi seçer
3. Sonuçlar        →  Call ID, Room Name, Duration, Direction
                       Client A (karşı taraf) / Client B (log sahibi)
                       PN Status, Flow Grid, Root Cause, Timeline
                       Secondary Issues, Classification
```

---

## API Endpoints

### `POST /api/preview-upload`
Dosyayı yükler, platform algılar, VoIP TxnID'leri tespit eder. Analiz yapmaz.

### `POST /api/analyze-case` ⭐ Ana endpoint
Birleşik analiz. txn_id ve/veya zaman aralığı ile odaklanmış analiz yapar.

| Parametre | Zorunlu | Açıklama |
|---|---|---|
| `file` | Evet | Log dosyası (.txt, .log, .zip) — max 50MB |
| `txn_id` | Hayır* | Transaction ID (ör: `DwJlk-9`, `868d8ccc-...`) |
| `start_time` | Hayır* | Başlangıç zamanı |
| `end_time` | Hayır* | Bitiş zamanı |

*En az bir filtre gereklidir.

```bash
curl -F "file=@log.zip" "http://localhost:8000/api/analyze-case?txn_id=DwJlk-9"
```

**Yanıt:** call_ids, room_names, classification, root_cause, summary, flow, secondary_issues, timeline, analysis_result (caller_msisdn, callee_msisdn, call_direction, call_duration_sec).

### Diğer Endpoints

| Endpoint | Açıklama |
|---|---|
| `GET /health` | Servis sağlık kontrolü |
| `POST /api/analyze` | Tüm dosyayı session'lara ayırıp analiz eder |
| `POST /api/analyze-txn` | Eski txnId endpoint (analyze-case önerilir) |
| `POST /api/scan-critical` | Kritik vaka taraması |
| `POST /api/scan-all` | Tüm session'ları analiz, özet istatistik |
| `GET /api/dashboard` | Dashboard istatistikleri |
| `GET /api/history` | Analiz geçmişi |
| `GET /api/history/{id}` | Detaylı sonuç |
| `GET /api/history-filtered` | Filtrelenmiş geçmiş |
| `DELETE /api/history/{id}` | Kayıt silme |
| `POST /api/export` | Rapor export |
| `GET /api/report/{id}/executive` | Yönetici özeti |
| `GET /api/report/{id}/technical` | Teknik detay raporu |
| `GET /api/report/{id}/full` | Tam JSON rapor |

---

## Analiz Pipeline (txnId Modu)

```
1. txnId içeren tüm log satırlarını bul
2. callId / roomName / jid çıkar (iOS "cid" JSON + Android callId: format)
   → Android UUID txnId ise otomatik callId olarak kabul et
   → ±10 komşu satır taraması + context-wide re-extraction
3. ±30s bağlam penceresi oluştur
4. Pencere içinde identifier + VoIP tag eşleşen satırları topla
5. Parse → Event extraction (124 regex)
6. PN tespiti (20+ pattern + event correlation)
7. Flow status detection (PN → Token → XMPP → ICE → Media)
8. Client A/B tespiti (remoteJabberID, from_jid, to_jid, roomName pattern)
9. Timeline (dedup + max 15 event öncelik sıralaması)
10. Sınıflandırma (10 kademeli pipeline)
11. Secondary issues + Türkçe root_cause + summary
```

---

## Sınıflandırma Tablosu

| Classification | Anlam | Seviye |
|---|---|---|
| `CALL_SUCCESS` | Çağrı başarıyla tamamlandı | ✅ |
| `NORMAL_USER_TERMINATION` | Karşı taraf kapattı | ✅ |
| `CLIENT_CRASH` | JS/Hermes çökmesi WebRTC'yi sonlandırdı | 🔴 |
| `MEDIA_FAILURE` | Jingle timeout / ICE fail / medya kurulamadı | 🔴 |
| `PN_FAILURE` | Push notification cihaza ulaşmadı | 🔴 |
| `TOKEN_DELAY` | Token PN'de hazır değildi, sonra alındı | ⚠️ |
| `RACE_CONDITION` | PN geldi ama token hiç hazır olmadı | ⚠️ |
| `NETWORK_FAILURE` | XMPP bağlantısı kurulamadı/koptu | 🔴 |
| `XMPP_FAILURE` | XMPP zaman aşımı / DNS hatası | 🔴 |
| `ICE_FAILURE` | Peer-to-peer medya yolu kurulamadı | 🔴 |
| `GSM_CONFLICT` | GSM araması VoIP'i engelledi | ⚠️ |
| `DTLS_FAILURE` | DTLS handshake başarısız | 🔴 |
| `TIMEOUT_FAILURE` | Kurulum başladı ama tamamlanamadı | 🔴 |
| `CALL_MISSED` | Çağrı çaldı ama cevaplanmadı | ℹ️ |
| `CALL_UNREACHABLE` | Hedef cihaz ulaşılamaz | 🔴 |
| `UNKNOWN_FAILURE` | Yetersiz log verisi | ❓ |

---

## Teknoloji Yığını

| Katman | Teknoloji | Versiyon |
|---|---|---|
| Backend | Python, FastAPI, Pydantic 2, uvicorn | 3.13, 0.115, 2.9, 0.30 |
| Frontend | Next.js, React, TypeScript, Tailwind CSS | 14.2, 18.3, 5.4, 3.4 |
| Veritabanı | SQLite3 (WAL mode) | Built-in |
| Proxy | Next.js rewrites | `/api/*` → `localhost:8000` |

---

## Tasarım İlkeleri

- **Tahmin yok** — Sadece log kanıtına dayalı analiz
- **Deterministik** — Aynı log her zaman aynı sonucu verir
- **Kural tabanlı** — Teşhis tamamen deterministik rule engine ile yapılır
- **Türkçe çıktı** — Root cause ve summary Türkçe üretilir
- **Genişletilebilir** — Yeni regex pattern / sınıflandırma kuralı eklemek kolay

---

## Sık Karşılaşılan Sorunlar

| Sorun | Çözüm |
|---|---|
| `ModuleNotFoundError` | venv aktif değil → `source venv/bin/activate` |
| `ECONNREFUSED` frontend'den | Backend çalışmıyor → önce backend başlat |
| Port meşgul | `lsof -ti:8000 \| xargs kill -9` |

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

Sonuç olarak **deterministik root cause analizi** üretir — tahmin yapmaz, sadece log kanıtı kullanır.

---

## Temel Özellikler

- **txnId-driven analiz** — Belirli bir txnId etrafında ±30s bağlam penceresi ile odaklanmış analiz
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
│   │   ├── android_parser.py       # Android log parser (Logcat formatı)
│   │   ├── ios_parser.py           # iOS log parser (os_log/NSLog)
│   │   └── log_parser.py           # Platform algılama, ZIP extract, fallback logic
│   ├── event_engine/
│   │   ├── engine.py               # 124 regex pattern ile VoIP event extraction
│   │   └── time_filter.py          # Zaman aralığı filtreleme
│   ├── txn_analyzer/
│   │   └── analyzer.py             # txnId-driven PN Case Analysis motoru
│   │                                 # (PN tespiti, flow detection, classification,
│   │                                 #  secondary issues, timeline limiting, summary)
│   ├── sessionizer/
│   │   └── sessionizer.py          # call_id / room / time-clustering ile session gruplama
│   ├── timeline/
│   │   └── builder.py              # Kronolojik timeline + delta_ms hesaplama
│   ├── rule_engine/
│   │   └── rules.py                # Standart 13-kural sınıflandırma motoru (fallback)
│   ├── ai_explainer/
│   │   ├── explainer.py            # Doğal dil açıklama üretici
│   │   └── report_generator.py     # Yapılandırılmış rapor üretici
│   └── storage/
│       └── db.py                   # SQLite kalıcı depolama (analysis_history)
│
├── frontend/                       # Next.js 14 frontend (TypeScript)
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx          # Root layout
│   │   │   ├── page.tsx            # Ana sayfa — dosya yükleme, analiz, sonuç gösterimi
│   │   │   └── globals.css         # Dark theme stiller
│   │   ├── components/
│   │   │   ├── TxnResult.tsx       # txnId analiz sonuçları (flow grid, PN status,
│   │   │   │                         # root cause, secondary issues, timeline)
│   │   │   ├── CallTimeline.tsx    # Görsel timeline bileşeni
│   │   │   ├── ClassificationBadge.tsx  # Renkli sınıflandırma badge'i
│   │   │   ├── AnalysisResult.tsx  # Genel analiz sonuç kartı
│   │   │   └── LogUploader.tsx     # Drag & drop dosya yükleme
│   │   └── lib/
│   │       └── api.ts              # Backend API client, TypeScript interface'ler
│   ├── next.config.js              # API proxy → localhost:8000
│   ├── tailwind.config.js
│   └── package.json
│
├── data/                           # Gerçek BiP log dosyaları (gitignore'da)
├── examples/                       # Örnek test logları
└── .gitignore
```

---

## Kurulum & Çalıştırma

### Gereksinimler

| Araç | Min. Versiyon | Kontrol |
|---|---|---|
| Python | 3.13+ | `python3.13 --version` |
| Node.js | 18+ | `node --version` |
| npm | 9+ | `npm --version` |

---

### 1. Backend Kurulumu

```bash
cd /Users/ali/Desktop/turkcell/NP_AI

# venv oluştur (ilk seferde)
python3.13 -m venv venv

# venv aktifleştir
source venv/bin/activate

# bağımlılıkları yükle
pip install -r backend/requirements.txt
```

### 2. Frontend Kurulumu

```bash
cd /Users/ali/Desktop/turkcell/NP_AI/frontend
npm install
```

### 3. Çalıştırma

**Terminal 1 — Backend (port 8000):**
```bash
cd /Users/ali/Desktop/turkcell/NP_AI
source venv/bin/activate
cd backend && uvicorn main:app --reload --port 8000
```

**Terminal 2 — Frontend (port 3000):**
```bash
cd /Users/ali/Desktop/turkcell/NP_AI/frontend
npm run dev
```

**Tarayıcı:** http://localhost:3000

### Sağlık Kontrolü

```bash
curl http://localhost:8000/health
# → {"status":"ok","service":"NP_AI VoIP Log Analyzer"}
```

---

## API Endpoints

### `GET /health`
Servis sağlık kontrolü.

### `POST /api/analyze-case` (Ana endpoint)
Birleşik analiz. txnId ve/veya zaman aralığı ile odaklanmış analiz yapar.

| Parametre | Zorunlu | Açıklama |
|---|---|---|
| `file` | Evet | Log dosyası (.txt, .log, .zip) — max 50MB |
| `txn_id` | Hayır* | Transaction ID (ör: `mn7Tk-10`) |
| `start_time` | Hayır* | Başlangıç zamanı (ör: `2024-06-15 14:20:00`) |
| `end_time` | Hayır* | Bitiş zamanı |

*En az bir filtre (txn_id veya zaman aralığı) gereklidir.

```bash
curl -F "file=@905317649510_ApplicationLogs.txt" \
     "http://localhost:8000/api/analyze-case?txn_id=mn7Tk-10"
```

**Yanıt:** classification, root_cause (TR), summary (TR), flow durumları, secondary issues, timeline, PN status.

### `POST /api/analyze`
Tüm dosyayı analiz eder, bulunan tüm session'ları döner.

### `POST /api/analyze-txn`
Eski txnId endpoint'i (analyze-case kullanılması önerilir).

### `GET /api/history?limit=50`
Son analiz geçmişini döner.

### `GET /api/history/{id}`
Belirli bir analiz sonucunun detayını döner.

---

## Analiz Pipeline

### txnId Modu (Ana akış)

```
1. txnId içeren tüm log satırlarını bul
2. Bu satırlardan callId / roomName / jid çıkar
3. txnId zaman damgasından ±30s bağlam penceresi oluştur
4. Pencere içinde txnId + callId + VoIP tag'leri ile ilgili satırları topla
5. Parse → Event extraction (124 regex)
6. PN tespiti (20+ pattern, doğrudan + event correlation)
7. Flow status detection (PN → Token → XMPP → ICE → Media)
8. Timeline oluştur (dedup + max 15 event öncelik sıralaması)
9. Sınıflandırma (10 kademeli pipeline)
10. Secondary issues tespit
11. Türkçe root_cause + summary üret
```

### Genel Mod

```
Raw Log → Parser → Event Engine → Sessionizer → Timeli┌─────────────────────────────────────────────────────┐
│              VoIP ÇAĞRI AKIŞ DİYAGRAMI              │
├─────────────────────────────────────────────────────┤
│                                                     │
│   Arayan Cihaz (Caller)                             │
│        ↓                                            │
│   Sunucu Çağrı İsteği (Backend Call Request)        │
│        ↓                                            │
│   Push Notification (FCM / APNs)                    │
│        ↓                                            │
│   Uygulama Uyanışı (App Wake / CallKit)             │
│        ↓                                            │
│   Token Kontrolü (Authentication)                   │
│        ↓                                            │
│   XMPP Sinyalleşme Bağlantısı                      │
│        ↓                                            │
│   RINGING / Çağrı Sinyali                           │
│        ↓                                            │
│   ICE / DTLS Müzakeresi (Peer-to-Peer Yol Bulma)   │
│        ↓                                            │
│   Medya Akışı (Ses / Görüntü)                      │
│        ↓                                            │
│   Çağrı Kuruldu (Call Established)                  │
│                                                     │
└─────────────────────────────────────────────────────┘┌─────────────────────────────────────────────────────────┐
│            SİSTEM MİMARİSİ AKIŞ DİYAGRAMI              │
├─────────────────────────────────────────────────────────┤
│                                                         │
│   Yüklenen Log Dosyası (.txt / .log / .zip)             │
│        ↓                                                │
│   Platform Algılama (Android / iOS)                     │
│        ↓                                                │
│   Log Parser (7 farklı format desteği)                  │
│        ↓                                                │
│   Event Extraction Engine (124 regex pattern)           │
│        ↓                                                │
│   txnId Bağlam Penceresi (±30 saniye)                   │
│        ↓                                                │
│   Flow Status Detection + Event Correlation             │
│        ↓                                                │
│   Rule-Based Classification Engine                      │
│        ↓                                                │
│   Kök Neden Açıklaması (Türkçe) + Timeline             │
│        ↓                                                │
│   Frontend Görselleştirme                               │
│        ↓                                                │
│   SQLite Kalıcı Depolama                                │
│                                                         │
└─────────────────────────────────────────────────────────┘ne → Rule Engine → Explainer
```

---

## Sınıflandırma Tablosu

| Classification | Anlam | Seviye |
|---|---|---|
| `CALL_SUCCESS` | Çağrı başarıyla tamamlandı | ✅ Başarılı |
| `NORMAL_USER_TERMINATION` | Karşı taraf kapattı | ✅ Başarılı |
| `CLIENT_CRASH` | JS/Hermes motor çökmesi WebRTC'yi sonlandırdı | 🔴 Kritik |
| `MEDIA_FAILURE` | Jingle timeout / ICE fail / medya kurulamadı | 🔴 Kritik |
| `PN_FAILURE` | Push notification cihaza ulaşmadı | 🔴 Kritik |
| `TOKEN_DELAY` | Token PN'de hazır değildi, sonra alındı | ⚠️ Uyarı |
| `RACE_CONDITION` | PN geldi ama token hiç hazır olmadı | ⚠️ Uyarı |
| `NETWORK_FAILURE` | XMPP bağlantısı kurulamadı/koptu | 🔴 Kritik |
| `XMPP_FAILURE` | XMPP zaman aşımı / DNS hatası | 🔴 Kritik |
| `ICE_FAILURE` | Peer-to-peer medya yolu kurulamadı | 🔴 Kritik |
| `GSM_CONFLICT` | GSM araması VoIP'i engelledi | ⚠️ Uyarı |
| `DTLS_FAILURE` | DTLS handshake başarısız | 🔴 Kritik |
| `TIMEOUT_FAILURE` | Kurulum başladı ama tamamlanamadı | 🔴 Kritik |
| `CALL_MISSED` | Çağrı çaldı ama cevaplanmadı | ℹ️ Bilgi |
| `CALL_UNREACHABLE` | Hedef cihaz ulaşılamaz | 🔴 Kritik |
| `UNKNOWN_FAILURE` | Yetersiz log verisi | ❓ Belirsiz |

---

## Örnek txnId Analiz Çıktısı

```json
{
  "success": true,
  "mode": "txn",
  "txn_id": "mn7Tk-10",
  "pn_status": "RECEIVED",
  "classification": "CLIENT_CRASH",
  "root_cause": "PN başarıyla iletildi ve çağrı akışı başladı. P2P sinyalleşme sırasında Jingle IQ zaman aşımı oluştu. JavaScript motorunda ölümcül bir çökme (Hermes'te ReferenceError) WebRTC yığınını sonlandırdı. Çağrı devam edemedi. Bu bir istemci tarafı SDK hatasıdır.",
  "summary": "[CLIENT_CRASH] PN alındı (doğrudan). Çağrı akışı başladı ancak ölümcül JS motor çökmesi WebRTC yığınını sonlandırdı.",
  "secondary_issues": [
    "Token senkronizasyon gecikmesi — PN geldiğinde token hazır değildi, sonra alındı",
    "Jingle IQ zaman aşımı — P2P session-accept karşı tarafça zamanında onaylanmadı",
    "ICE/çağrı kurulum süresi eşik değerini aştı",
    "JavaScript motor çökmesi (Hermes/RCT)",
    "Çağrı cevaplanmasına rağmen medya kurulamadı"
  ],
  "flow": {
    "app_wake": true,
    "token": "DELAYED_THEN_READY",
    "xmpp": "CONNECTED",
    "ice": "TIMEOUT",
    "media": "NOT_ACTIVE",
    "ringing": true,
    "call_answered": true,
    "jingle_timeout": true,
    "js_crash": true
  },
  "total_events": 42,
  "analysis_result": {
    "timeline": [
      { "event_type": "VOIP_PN_IOS", "delta_ms": 0 },
      { "event_type": "TOKEN_MISSING", "delta_ms": 12 },
      { "event_type": "XMPP_CONNECTED", "delta_ms": 1250 },
      { "event_type": "CALL_ANSWERED", "delta_ms": 5400 },
      { "event_type": "JS_CRASH", "delta_ms": 18200 }
    ]
  }
}
```

---

## Teknoloji Yığını

| Katman | Teknoloji | Versiyon |
|---|---|---|
| Backend | Python, FastAPI, Pydantic 2, uvicorn | 3.13, 0.115, 2.9, 0.30 |
| Frontend | Next.js, React, TypeScript, Tailwind CSS | 14.2, 18.3, 5.4, 3.4 |
| Veritabanı | SQLite3 | Built-in |
| Proxy | Next.js rewrites | `/api/*` → `localhost:8000` |

---

## Tasarım İlkeleri

- **Tahmin yok** — Sadece log kanıtına dayalı analiz
- **Hallucination yok** — Olmayan event üretilmez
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
| `pydantic-core build error` | Python 3.14 desteklemiyor → `python3.13` kullan |
| Port meşgul | `lsof -ti:8000 \| xargs kill -9` |

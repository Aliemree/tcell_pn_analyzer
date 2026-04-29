# NP_AI — VoIP Log Analysis System

Production-grade VoIP log analysis platform for **Push Notification (PN)**, **XMPP signaling**, and **WebRTC media** call flow diagnostics.

Designed for telecom-grade debugging of Android & iOS mobile application logs.

---

## 🎯 Ne Yapar?

Yüklenen ham mobil logları analiz ederek şu soruları cevaplayır:

| Soru | Tespit Edilen Olay |
|---|---|
| Push Notification ulaştı mı? | `PN_RECEIVED` / `PN_FAILURE` |
| Uygulama uyandı mı? | `APP_WAKE` |
| Token hazır mıydı? | `TOKEN_READY` / `TOKEN_MISSING` |
| XMPP bağlantısı kuruldu mu? | `XMPP_CONNECTED` / `XMPP_ERROR` |
| Oda'ya katılım oldu mu? | `ROOM_JOINED` |
| ICE bağlantısı başarılı mı? | `ICE_CONNECTED` / `ICE_FAILED` |
| Medya aktı mı? | `MEDIA_FLOWING` (CONNECTION_STATS) |
| Çağrı neden bitti? | `CALL_TERMINATED` + reason |

Sonuç olarak **deterministik root cause analizi** üretir — tahmin yapmaz, sadece log kanıtı kullanır.

---

## 📂 Proje Yapısı

```
NP_AI/
├── backend/                    # FastAPI backend
│   ├── main.py                 # API entry point
│   ├── requirements.txt        # Python bağımlılıkları
│   ├── models/
│   │   └── schemas.py          # Pydantic data modelleri
│   ├── parser/
│   │   ├── android_parser.py   # Android (Logcat/App) log parser
│   │   ├── ios_parser.py       # iOS (os_log/NSLog) log parser
│   │   └── log_parser.py       # Unified parser + ZIP extract + platform detection
│   ├── event_engine/
│   │   └── engine.py           # 40+ regex rule ile VoIP event extraction
│   ├── sessionizer/
│   │   └── sessionizer.py      # call_id / room / time-clustering ile session gruplama
│   ├── timeline/
│   │   └── builder.py          # Kronolojik timeline + delta_ms hesaplama
│   ├── rule_engine/
│   │   └── rules.py            # Deterministik 10-kural sınıflandırma motoru
│   └── ai_explainer/
│       └── explainer.py        # Doğal dil açıklama üretici
├── frontend/                   # Next.js 14 frontend
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx
│   │   │   ├── page.tsx        # Ana sayfa
│   │   │   └── globals.css
│   │   ├── components/
│   │   │   ├── LogUploader.tsx          # Drag & drop dosya yükleme
│   │   │   ├── AnalysisResult.tsx       # Sonuç kartı
│   │   │   ├── CallTimeline.tsx         # Görsel timeline
│   │   │   └── ClassificationBadge.tsx  # Renkli durum badge
│   │   └── lib/
│   │       └── api.ts          # Backend API client
│   ├── package.json
│   ├── next.config.js          # API proxy → localhost:8000
│   ├── tailwind.config.js
│   └── tsconfig.json
└── examples/                   # Örnek test logları
    ├── sample_success_call.txt
    ├── sample_race_condition.txt
    ├── sample_ice_failure.txt
    └── sample_gsm_conflict.txt
```

---

## ⚙️ Kurulum & Çalıştırma

### Gereksinimler

| Araç | Min. Versiyon | Kontrol Komutu |
|---|---|---|
| Python | 3.13+ | `python3.13 --version` |
| Node.js | 18+ | `node --version` |
| npm | 9+ | `npm --version` |

> macOS'ta yoksa: `brew install python@3.13 node`

---

### 1️⃣ Virtual Environment (venv) Kurulumu

Backend'in tüm Python bağımlılıkları izole bir venv içinde çalışır. **İlk kurulumda bir kez yapılır:**

```bash
# Proje kök dizinine git
cd /Users/ali/Desktop/turkcell/NP_AI

# venv oluştur (proje kök dizininde)
python3.13 -m venv venv

# venv'i aktifleştir
source venv/bin/activate

# Bağımlılıkları yükle
pip install --upgrade pip
pip install -r backend/requirements.txt
```

Aktifken terminal'de `(venv)` prefix'i görünür. Çıkmak için: `deactivate`

---

### 2️⃣ Backend (FastAPI) Çalıştırma

Backend **port 8000**'de çalışır. Her çalıştırmada venv aktif olmalıdır:

```bash
# Proje kök dizinine git
cd /Users/ali/Desktop/turkcell/NP_AI

# venv aktifleştir
source venv/bin/activate

# backend'i başlat (hot-reload açık)
cd backend
uvicorn main:app --reload --port 8000
```

Başarılı çıktı:
```
INFO:     Uvicorn running on http://127.0.0.1:8000
INFO:     Application startup complete.
```

Test etmek için **ayrı bir terminal'de:**
```bash
curl http://localhost:8000/health
# → {"status":"ok","service":"NP_AI VoIP Log Analyzer"}
```

---

### 3️⃣ Frontend (Next.js) Çalıştırma

Frontend **port 3000**'de çalışır ve API isteklerini otomatik olarak backend'e proxy'ler.

**İlk kurulumda bir kez:**
```bash
cd /Users/ali/Desktop/turkcell/NP_AI/frontend
npm install
```

**Her çalıştırmada:**
```bash
cd /Users/ali/Desktop/turkcell/NP_AI/frontend
npm run dev
```

Başarılı çıktı:
```
▲ Next.js 14.2.15
- Local:   http://localhost:3000
✓ Ready
```

---

### 🚀 Hızlı Başlatma (Her İki Servis)

**Terminal 1 — Backend:**
```bash
cd /Users/ali/Desktop/turkcell/NP_AI
source venv/bin/activate
cd backend && uvicorn main:app --reload --port 8000
```

**Terminal 2 — Frontend:**
```bash
cd /Users/ali/Desktop/turkcell/NP_AI/frontend
npm run dev
```

**Tarayıcı:** http://localhost:3000

---

### ⛔ Sık Karşılaşılan Sorunlar

| Sorun | Çözüm |
|---|---|
| `source: no such file or directory: venv/bin/activate` | Terminal'in cwd'si `backend/` klasöründe olmalı |
| `ModuleNotFoundError` | venv aktifleştirilmemiş → `source venv/bin/activate` |
| Frontend "Couldn't find pages" hatası | `cd frontend` yapıldığından emin olun |
| `ECONNREFUSED` frontend'den | Backend çalışmıyor → önce backend'i başlatın |
| `pydantic-core build error` | Python 3.14 desteklemiyor → `python3.13` kullanın |

---

## 🔌 API Endpoints

### `GET /health`

Sağlık kontrolü.

```json
{ "status": "ok", "service": "NP_AI VoIP Log Analyzer" }
```

### `POST /api/analyze`

Log dosyası yükleyerek analiz başlatır.

- **Content-Type:** `multipart/form-data`
- **Kabul edilen dosyalar:** `.txt`, `.log`, `.zip`
- **Maksimum boyut:** 50 MB

```bash
curl -F "file=@AndroidAppLogs.txt" http://localhost:8000/api/analyze
```

### `POST /api/analyze-text`

Ham log metni göndererek analiz yapar (test/debug için).

```bash
curl -X POST http://localhost:8000/api/analyze-text \
  -H "Content-Type: application/json" \
  -d '{"content": "...log text..."}'
```

---

## 📊 Sınıflandırma Tablosu

| Classification | Anlam | Severity |
|---|---|---|
| `CALL_SUCCESS` | Çağrı başarıyla tamamlandı | ✅ Success |
| `NORMAL_USER_TERMINATION` | Karşı taraf kapattı (hata değil) | ✅ Success |
| `PN_FAILURE` | Push notification cihaza ulaşmadı | ❌ Critical |
| `RACE_CONDITION` | PN geldi ama token hazır değildi | ⚠️ Warning |
| `NETWORK_FAILURE` | XMPP bağlantısı kurulamadı/koptu | ❌ Critical |
| `GSM_CONFLICT` | GSM araması VoIP'i engelledi | ⚠️ Warning |
| `ICE_FAILURE` | Peer-to-peer medya yolu kurulamadı | ❌ Critical |
| `TIMEOUT_FAILURE` | Kurulum başladı ama tamamlanamadı | ❌ Critical |
| `UNKNOWN_FAILURE` | Yetersiz log verisi | ⚠️ Unknown |

---

## 🔍 Analiz Pipeline

Loglar şu aşamalardan geçer:

```
Raw Log → Parser → Event Engine → Sessionizer → Timeline → Rule Engine → AI Explainer
```

1. **Parser** — Platform algılama (Android/iOS), satır ayrıştırma
2. **Event Engine** — 40+ regex pattern ile VoIP olayları çıkarma
3. **Sessionizer** — Olayları call session'lara gruplama (call_id → room → time clustering)
4. **Timeline** — Kronolojik sıralama, deduplicate, delta hesaplama
5. **Rule Engine** — 10 öncelikli kural ile deterministik sınıflandırma
6. **AI Explainer** — Sınıflandırma + timeline'dan doğal dil açıklama

---

## 📤 Örnek Çıktı

```json
{
  "call_id": null,
  "room_name": null,
  "classification": "CALL_SUCCESS",
  "root_cause": "Call completed successfully. Duration: 190.0s. Termination reason: other_party_left.",
  "timeline": [
    { "timestamp": "2024-06-15 14:20:01.123", "event_type": "PN_RECEIVED", "delta_ms": 0 },
    { "timestamp": "2024-06-15 14:20:01.250", "event_type": "APP_WAKE", "delta_ms": 127 },
    { "timestamp": "2024-06-15 14:20:02.800", "event_type": "XMPP_CONNECTED", "delta_ms": 1677 },
    { "timestamp": "2024-06-15 14:20:07.200", "event_type": "ICE_CONNECTED", "delta_ms": 6077 },
    { "timestamp": "2024-06-15 14:20:07.500", "event_type": "MEDIA_FLOWING", "delta_ms": 6377 },
    { "timestamp": "2024-06-15 14:23:18.200", "event_type": "CALL_TERMINATED", "delta_ms": 197077 }
  ],
  "explanation": "Push notification successfully reached the device. The application woke up from background state. XMPP signaling connection was established successfully. ICE negotiation succeeded. Media connection was successfully established. Call duration: 3 minutes 10 seconds. Call ended normally when the other party left the conversation. VERDICT: Call completed successfully with no issues detected.",
  "platform": "android",
  "call_duration_sec": 190.0,
  "event_count": 18
}
```

---

## ⚠️ Tasarım İlkeleri

- **Tahmin yok** — Sadece log kanıtına dayalı analiz
- **Hallucination yok** — Olmayan event üretilmez
- **Deterministik** — Aynı log her zaman aynı sonucu verir
- **AI sadece açıklama için** — Teşhis tamamen kural tabanlı
- **Genişletilebilir** — Yeni pattern/kural eklemek kolay

---

## 🧪 Test

`examples/` klasöründeki 4 örnek log ile tüm ana senaryolar test edilebilir:

```bash
# Backend pipeline testi
cd backend
source venv/bin/activate
python -c "
import sys; sys.path.insert(0, '.')
from parser.log_parser import parse_log_content
from event_engine.engine import extract_events
from sessionizer.sessionizer import sessionize
from rule_engine.rules import classify
import os
for f in sorted(os.listdir('../examples')):
    with open(f'../examples/{f}') as fh:
        content = fh.read()
    platform, lines = parse_log_content(content)
    events = extract_events(lines)
    sessions = sessionize(events, platform)
    for s in sessions:
        cls, cause = classify(s)
        print(f'{f}: {cls.value}')
"
```

Beklenen çıktı:

```
sample_gsm_conflict.txt: GSM_CONFLICT
sample_ice_failure.txt: ICE_FAILURE
sample_race_condition.txt: RACE_CONDITION
sample_success_call.txt: CALL_SUCCESS
```

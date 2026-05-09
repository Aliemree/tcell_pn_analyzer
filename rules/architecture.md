# NP_AI — Proje Mimarisi

## Tek Cümle
Turkcell BiP VoIP loglarını analiz eden, 124 regex ile event çıkaran, deterministik root cause üreten fullstack uygulama.

## Tech Stack
- **Backend:** Python 3.13, FastAPI 0.115, Pydantic 2.9, uvicorn 0.30, SQLite (WAL)
- **Frontend:** Next.js 14.2.15, React 18, TypeScript 5, Tailwind CSS 3
- **LLM:** Kullanılmıyor! Tamamen deterministik, template-based.

## Dizin Yapısı
```
NP_AI/
├── backend/
│   ├── main.py                 # FastAPI app, 6 endpoint
│   ├── models/schemas.py       # Pydantic modeller, 49 EventType, 18 Classification
│   ├── parser/                 # Log parse (Android 7 format, iOS 3 format)
│   │   ├── log_parser.py       # Platform algılama, ZIP extract, fallback
│   │   ├── android_parser.py   # 7 regex format (Logcat, Slash, BiP, App, ISO, Simple, fallback)
│   │   └── ios_parser.py       # 3 regex format (os_log, NSLog, Xcode)
│   ├── event_engine/
│   │   ├── engine.py           # 124 regex → VoIP event çıkarma (first-match-wins)
│   │   └── time_filter.py      # Zaman aralığı filtreleme
│   ├── txn_analyzer/analyzer.py # ANA MODÜL — txnId-driven analiz, 10 kademeli sınıflandırma
│   ├── sessionizer/sessionizer.py # callId → roomName → time clustering gruplama
│   ├── timeline/builder.py     # Kronolojik timeline + delta_ms
│   ├── rule_engine/rules.py    # 13-kural standart sınıflandırma (fallback)
│   ├── ai_explainer/
│   │   ├── explainer.py        # İngilizce template-based açıklama
│   │   └── report_generator.py # Structured text report
│   └── storage/db.py           # SQLite kalıcı depolama
├── frontend/
│   ├── src/app/page.tsx        # Ana sayfa (dosya yükleme + analiz)
│   ├── src/app/history/page.tsx # Geçmiş analizler
│   ├── src/components/
│   │   ├── TxnResult.tsx       # TXN analiz sonuçları (flow grid, root cause, timeline)
│   │   ├── AnalysisResult.tsx  # Genel analiz sonuç kartı
│   │   ├── CallTimeline.tsx    # Dikey timeline görselleştirme
│   │   ├── ClassificationBadge.tsx # Renkli sınıflandırma badge
│   │   └── LogUploader.tsx     # Drag & drop dosya yükleme
│   ├── src/lib/api.ts          # API client + TypeScript interface'ler
│   └── next.config.js          # /api/* → localhost:8000 proxy (CORS yok)
├── data/                       # Gerçek log dosyaları (gitignore'da)
├── examples/                   # Örnek test logları
└── rules/                      # Bu klasör — proje referans dokümanları
```

## Veri Akışı (Pipeline)
```
Raw Log File
    ↓
Parser (platform algılama → Android/iOS parser)
    ↓
Event Engine (124 regex → LogEvent listesi, dedup)
    ↓
┌─────────────┐     ┌──────────────────┐
│ Genel Mod   │     │ TXN Modu (ana)   │
│ Sessionizer │     │ txnId ±30s       │
│ → Timeline  │     │ callId/room/jid  │
│ → Classify  │     │ context toplama  │
│ → Explain   │     │ PN detection     │
│ → Report    │     │ Flow detection   │
└─────────────┘     │ 10-kademeli cls  │
                    │ Secondary issues │
                    │ Türkçe summary   │
                    └──────────────────┘
    ↓
SQLite'a kaydet
    ↓
JSON Response → Next.js Frontend
```

## API Endpoints
| Endpoint              | Metod | Açıklama                              |
|-----------------------|-------|---------------------------------------|
| `/health`             | GET   | Sağlık kontrolü                       |
| `/api/analyze`        | POST  | Genel analiz (tüm session'lar)        |
| `/api/analyze-text`   | POST  | Raw text body ile analiz              |
| `/api/analyze-txn`    | POST  | txnId odaklı analiz (eski endpoint)   |
| `/api/analyze-case`   | POST  | **ANA ENDPOINT** — birleşik analiz    |
| `/api/history`        | GET   | Geçmiş analizler                      |
| `/api/history/{id}`   | GET   | Tekil analiz detayı                   |

# Frontend Referans

## Bileşen Hiyerarşisi

```
layout.tsx (Root — html/body, dark theme)
├── page.tsx (Ana sayfa)
│   ├── LogUploader — Drag & drop dosya yükleme
│   ├── [txnId input] — Transaction ID text input
│   ├── [time range inputs] — Start/End time inputs
│   ├── [Analyze button] — analyzeCase() API çağrısı
│   ├── TxnResult — TXN modu sonuçları
│   │   ├── ClassificationBadge — Renkli badge
│   │   ├── FlowStatus grid — 10 hücrelik akış durumu
│   │   └── CallTimeline — Dikey timeline
│   └── AnalysisResult (map) — Zaman aralığı sonuçları
│       ├── ClassificationBadge
│       ├── StatusCell grid — 5 hücrelik durum
│       ├── CallTimeline
│       └── [Structured Report tab] — pre/mono text
└── history/page.tsx — Geçmiş analizler tablosu
```

## State Yönetimi (page.tsx)

```typescript
pendingFile: File | null        // Yüklenen dosya
fileName: string | null         // Dosya adı gösterimi
txnId: string                   // Transaction ID input
startTime: string               // Başlangıç zamanı
endTime: string                 // Bitiş zamanı
loading: boolean                // Analiz devam ediyor mu
caseResult: AnalyzeCaseResponse | null  // API yanıtı
error: string | null            // Hata mesajı
```

## API Client (lib/api.ts)

### Interface'ler
- `TimelineEntry` — timestamp, event_type, description, delta_ms
- `AnalysisResult` — classification, root_cause, timeline, explanation, status alanları
- `TxnAnalysisResponse` — found, txn_id, flow, classification, root_cause, summary
- `AnalyzeCaseResponse` — success, mode, tüm alanlar birleşik
- `HistoryEntry` — id, created_at, txn_id, classification, summary

### Fonksiyonlar
- `analyzeLog(file, startTime?, endTime?)` → UploadResponse (`/api/analyze`)
- `analyzeTxn(file, txnId, startTime?, endTime?)` → TxnAnalysisResponse (`/api/analyze-txn`)
- `analyzeCase(file, txnId?, startTime?, endTime?)` → AnalyzeCaseResponse (`/api/analyze-case`)
- `getHistory(limit?)` → { history: HistoryEntry[] } (`/api/history`)

### API Base
- `const API_BASE = "/api"` — next.config.js rewrites ile backend'e proxy

## Renk Sistemi (globals.css)

```css
--bg-primary: #0f1219     /* Ana arka plan (koyu lacivert-siyah) */
--bg-secondary: #1a1f2e   /* İkincil arka plan */
--bg-card: #222839        /* Kart arka planı */
--text-primary: #e2e8f0   /* Ana metin (açık gri) */
--text-secondary: #94a3b8 /* İkincil metin */
--accent: #3b82f6         /* Vurgu rengi (mavi) */
--success: #10b981        /* Başarı (yeşil) */
--danger: #ef4444         /* Hata (kırmızı) */
--warning: #f59e0b        /* Uyarı (sarı) */
```

## Sınıflandırma Renk Eşleştirmesi (ClassificationBadge.tsx)

| Sınıflandırma | Metin Rengi | Arka Plan |
|--------------|-------------|-----------|
| CALL_SUCCESS, SUCCESS | emerald-300 | emerald-500/20 |
| NORMAL_USER_TERMINATION | emerald-300 | emerald-500/20 |
| PN_FAILURE | red-300 | red-500/20 |
| RACE_CONDITION, TOKEN_RACE_CONDITION | orange-300 | orange-500/20 |
| NETWORK_FAILURE, NETWORK_ISSUE | red-300 | red-500/20 |
| GSM_CONFLICT | yellow-300 | yellow-500/20 |
| ICE_FAILURE | red-300 | red-500/20 |
| MEDIA_FAILURE | red-300 | red-500/20 |
| CLIENT_CRASH | rose-300 | rose-500/20 |
| CALL_MISSED, USER_NO_ANSWER | amber-300 | amber-500/20 |
| TOKEN_DELAY | yellow-300 | yellow-500/20 |
| TIMEOUT_FAILURE | orange-300 | orange-500/20 |

## Event İkon Haritası (CallTimeline.tsx)

Önemli olanlar:
- 📩 PN_RECEIVED, VOIP_PN, VOIP_PN_IOS
- 📱 APP_WAKE
- 🔑 TOKEN_READY / ⚠️ TOKEN_MISSING
- ✅ XMPP_CONNECTED / ❌ XMPP_ERROR
- 🔔 RINGING
- 🔗 ICE_CONNECTED / 💔 ICE_FAILED
- 🎵 MEDIA_ESTABLISHED, MEDIA_FLOWING
- 📴 CALL_TERMINATED / 📵 CALL_MISSED
- 💥 JS_CRASH / ⏰ JINGLE_TIMEOUT, ICE_TIMEOUT

## TxnResult Flow Grid Hücreleri (10 adet)

1. App Wake — ACTIVE / NOT_ACTIVE
2. Token — READY / MISSING / DELAYED_THEN_READY
3. XMPP — CONNECTED / FAILED / TIMEOUT
4. Ringing — YES / NO
5. Answered — YES / NO
6. Conference — CONNECTED / NOT_ACTIVE
7. ICE — CONNECTED / CHECKING / FAILED
8. Media — ACTIVE / NOT_ACTIVE
9. Jingle — TIMEOUT / —
10. JS Crash — FAILED / —

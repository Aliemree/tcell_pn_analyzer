# Sayfa Planı & Routing

> Mevcut frontend yapısı korunarak eklenecek/genişletilecek sayfalar.

---

## Mevcut Sayfalar (KORUNACAK)

| URL | Dosya | Durum |
|-----|-------|-------|
| `/` | `src/app/page.tsx` | ✅ Mevcut — genişletilecek |
| `/history` | `src/app/history/page.tsx` | ✅ Mevcut — genişletilecek |

---

## Yeni Sayfalar

| URL | Dosya | Aşama | Açıklama |
|-----|-------|-------|----------|
| `/dashboard` | `src/app/dashboard/page.tsx` | 9 | İstatistik kartları, son analizler, top root causes |
| `/analysis/new` | `src/app/analysis/new/page.tsx` | 7 | Yeni analiz başlatma, upload, mod seçimi |
| `/analysis/[id]` | `src/app/analysis/[id]/page.tsx` | 7 | Analiz sonuç detayı — 8 sekme |
| `/history/[id]` | `src/app/history/[id]/page.tsx` | 8 | Geçmiş analiz detayı |
| `/cases/critical` | `src/app/cases/critical/page.tsx` | 9 | Kritik vakalar tablosu |

---

## Yeni Component'ler

| Component | Dosya | Aşama | Açıklama |
|-----------|-------|-------|----------|
| UploadPreviewCard | `components/UploadPreviewCard.tsx` | 2 | Upload sonrası dosya önizleme |
| AnalysisModeSelector | `components/AnalysisModeSelector.tsx` | 7 | 5 analiz modu seçimi |
| ConfidenceMeter | `components/ConfidenceMeter.tsx` | 6 | 0-100 güven skoru gösterimi |
| ClassificationBadge | `components/ClassificationBadge.tsx` | 7* | Mevcut varsa genişlet |
| SeverityBadge | `components/SeverityBadge.tsx` | 7 | critical/high/medium/low badge |
| PnStatusBadge | `components/PnStatusBadge.tsx` | 7 | PN durumu badge |
| HighLevelTimeline | `components/HighLevelTimeline.tsx` | 7 | Kullanıcı dostu akış çizelgesi |
| RawEventTimeline | `components/RawEventTimeline.tsx` | 7 | Teknik event listesi |
| EvidenceTable | `components/EvidenceTable.tsx` | 7 | Kanıt satırları tablosu |
| EvidenceDrawer | `components/EvidenceDrawer.tsx` | 7 | Kanıt detay panel/modal |
| RootCausePanel | `components/RootCausePanel.tsx` | 7 | Kök neden analizi paneli |
| ActionPlanPanel | `components/ActionPlanPanel.tsx` | 7 | Aksiyon önerileri listesi |
| TechnicalMetadataPanel | `components/TechnicalMetadataPanel.tsx` | 7 | Teknik metadata gösterimi |
| RawLogContextViewer | `components/RawLogContextViewer.tsx` | 7 | Raw log satırları görüntüleyici |
| ReportPanel | `components/ReportPanel.tsx` | 7+10 | Rapor sekmeleri + export |
| CriticalCasesTable | `components/CriticalCasesTable.tsx` | 9 | Kritik vakalar tablosu |
| EmptyAnalysisState | `components/EmptyAnalysisState.tsx` | 7 | Sonuç yok durumu |
| ParseWarningPanel | `components/ParseWarningPanel.tsx` | 7 | Parse uyarıları |
| ConsistencyWarningPanel | `components/ConsistencyWarningPanel.tsx` | 5 | Tutarlılık uyarıları |
| UserFriendlyMessage | `components/UserFriendlyMessage.tsx` | 7 | Hata/boş durum mesajları (7.19) |

---

## Navigation Yapısı

```
Sidebar veya Top Navigation:
├── Dashboard (/dashboard)
├── Yeni Analiz (/analysis/new)
├── Geçmiş (/history)
├── Kritik Vakalar (/cases/critical)
└── Ana Sayfa (/) — mevcut, korunacak
```

---

## API Endpoint Planı (Toplam)

### Mevcut (KORUNACAK)
| Method | URL | Açıklama |
|--------|-----|----------|
| GET | /health | Sağlık kontrolü |
| POST | /api/analyze | Zaman aralığı analizi |
| POST | /api/analyze-txn | TxnId ile analiz |
| POST | /api/analyze-case | Birleşik analiz |
| GET | /api/history | Geçmiş listesi |
| ??? | /api/??? | Mevcut diğerleri (analiz sırasında bulunacak) |

| Method | URL | Aşama | Açıklama |
|--------|-----|-------|----------|
| GET | /health | — | Sağlık kontrolü |
| POST | /api/analyze | — | Zaman aralığı analizi |
| POST | /api/analyze-txn | — | TxnId ile analiz |
| POST | /api/analyze-case | — | Birleşik analiz |
| GET | /api/history | — | Geçmiş listesi |
| GET | /api/history/{row_id} | — | Geçmiş detay (MEVCUT — genişletilecek) |

### Yeni (EKLENECEK)
| Method | URL | Aşama | Açıklama |
|--------|-----|-------|----------|
| POST | /api/preview-upload | 2 | Dosya önizleme |
| POST | /api/scan-critical | 9 | Otomatik kritik tarama |
| POST | /api/scan-all | 9 | Tüm çağrıları tara |
| GET | /api/dashboard | 9 | Dashboard istatistikleri |
| DELETE | /api/history/{id} | 8 | Geçmiş silme |
| GET | /api/report/{id}/executive | 10 | Executive rapor |
| GET | /api/report/{id}/technical | 10 | Teknik rapor |
| GET | /api/report/{id}/evidence | 10 | Kanıt raporu |
| GET | /api/report/{id}/full | 10 | Tam JSON export |
| POST | /api/raw-context | 7 | Raw log context |

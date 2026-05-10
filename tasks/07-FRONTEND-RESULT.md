# Aşama 7 — Frontend Sonuç Detay Sayfası

> **Amaç:** Analiz sonucunu 8 sekmeli, profesyonel ve SaaS kalitesinde bir arayüzle sunmak. Hem teknik bilmeyen hem teknik kullanıcıya uygun.

**Bağımlılık:** Aşama 6 tamamlanmış olmalı (tüm backend katmanları hazır)
**Dokunulacak dosyalar:** Frontend component'leri, `page.tsx` (genişletme), yeni sayfalar

---

## Task 7.0 — Layout & Navigation Genişletmesi (YENİ — Revizyon)
> **Sebep:** Mevcut sitede sadece sağ üstte küçük "📋 History" linki var. SaaS hissi için navigasyon gerekli. Bilmeyen kullanıcı sayfalar arası geçiş yapabilmeli.

- [ ] `layout.tsx`'e basit sidebar VEYA horizontal top navigation ekle (tasarım kararı implementasyonda alınacak)
- [ ] Navigation linkleri:
  - 🏠 Ana Sayfa (`/`)
  - 🔍 Yeni Analiz (`/analysis/new`)
  - 📋 Geçmiş (`/history`)
  - 📊 Dashboard (`/dashboard`)
  - ⚠️ Kritik Vakalar (`/cases/critical`)
- [ ] Mevcut layout tamamen KORUNACAK — sadece nav eklenir
- [ ] Mobile responsive: hamburger menü (768px breakpoint)
- [ ] Active route highlight (mavi/cyan accent)
- [ ] Logo/proje adı: "NP_AI — VoIP Log Analyzer"
- [ ] Mevcut dark theme'e uyumlu

---

## Task 7.1 — Sonuç Sayfası Layout & Routing
- [ ] `/analysis/[id]` route'u veya mevcut page.tsx üzerinde tab sistemi
- [ ] Üstte özet kartları şeridi (horizontal card bar)
- [ ] Altında 8 sekme (tab navigation)
- [ ] Responsive tasarım (mobile + desktop)
- [ ] Mevcut sayfalar BOZULMAYACAK

---

## Task 7.2 — Özet Kartları (Summary Cards Bar)
- [ ] Sayfanın en üstünde yatay kart şeridi
- [ ] Kartlar:
  1. **Classification** — ClassificationBadge component (renk kodlu)
  2. **Severity** — SeverityBadge (critical/high/medium/low/info)
  3. **Confidence Score** — ConfidenceMeter (Aşama 6'dan)
  4. **PN Status** — PnStatusBadge (received/inferred/not_found/unknown)
  5. **Platform** — Android/iOS/Mixed ikon + güven skoru
  6. **Call Status** — ACTIVE/TERMINATED/MISSED/FAILED ikon
  7. **Primary Root Cause** — kısa metin
- [ ] Her kart tıklanınca ilgili sekmeye scroll

---

## Task 7.3 — SeverityBadge & PnStatusBadge Component'leri
- [ ] `SeverityBadge.tsx`:
  - critical → kırmızı
  - high → turuncu
  - medium → sarı
  - low → mavi
  - info → gri
- [ ] `PnStatusBadge.tsx`:
  - RECEIVED → yeşil
  - INFERRED → sarı + "çıkarım" etiketi
  - NOT_FOUND → kırmızı
  - UNKNOWN → gri

---

## Task 7.4 — Sekme 1: Sade Özet (Plain Summary)
- [ ] Teknik bilmeyen kullanıcı için
- [ ] 4 soru-cevap formatı:
  1. **Ne oldu?** → 1-2 cümle
  2. **Kullanıcı ne yaşadı?** → 1 cümle
  3. **Çağrı hangi aşamada koptu?** → akış görseli veya metin
  4. **Sorun muhtemelen nerede?** → kategori (cihaz/network/backend/media/crash/veri yetersiz)
- [ ] Güven skoru gösterimi
- [ ] "Ne yapılmalı?" önerisi
- [ ] Örnek metin style: büyük font, sade dil, ikon destekli

---

## Task 7.5 — Sekme 2: Zaman Çizelgesi (Timeline)
- [ ] İki alt-tab:
  - **High-Level Timeline** — kullanıcı dostu
  - **Raw Event Timeline** — teknik detay

### High-Level Timeline:
- [ ] `HighLevelTimeline.tsx` component
- [ ] Dikey flow: PN → App Wake → Token → XMPP → Signaling → Ringing → Answer → ICE → Media → Termination
- [ ] Her adımda:
  - Status ikon: ✅ success / ⚠️ warning / ❌ failed / ❓ missing / 🔍 inferred / ❔ unknown
  - Timestamp
  - Kısa açıklama
  - Evidence count badge
  - "Kanıtları göster" butonu → evidence drawer açar

### Raw Event Timeline:
- [ ] `RawEventTimeline.tsx` component
- [ ] Tablo formatı: timestamp | event_type | category | source_file | line_number | severity | explanation
- [ ] Tekrarlı event'ler gruplanabilir: "XMPP_KEEPALIVE repeated 24 times"
- [ ] Filtreleme: event_type, category, severity
- [ ] Sıralama: timestamp (default), severity

---

## Task 7.6 — Sekme 3: Kök Neden (Root Cause)
- [ ] `RootCausePanel.tsx` component
- [ ] Gösterilecek:
  - **Primary Root Cause** — büyük badge + açıklama
  - **Secondary Issues** — küçük badge listesi
  - **Alternative Explanations** — collapse/expand
  - **Why this classification?** — detaylı açıklama
  - **Why not [X]?** — her alternatif classification için neden seçilmediği
  - **Missing evidence** — varsa liste
  - **Confidence breakdown** — skor dağılımı

---

## Task 7.7 — Sekme 4: Kanıt Satırları (Evidence)
- [ ] `EvidenceTable.tsx` component
- [ ] Tablo kolonları:
  - Importance (kritik/yüksek/orta/düşük) — renk kodlu
  - Timestamp
  - Event Type
  - Source File
  - Line Number
  - Pattern
  - Explanation
  - Raw Line Masked (kısa, truncated)
- [ ] Actions:
  - "Detay aç" → EvidenceDrawer
  - "Bağlamı göster" → Raw Log Context sekmesine git
  - "Kopyala" → masked line clipboard'a
  - "Timeline'da göster" → timeline sekmesinde highlight
- [ ] `EvidenceDrawer.tsx` — yan panel veya modal
  - Tüm evidence alanları
  - Raw line (masked)
  - ±5 satır context (masked)
  - Pattern match bilgisi
  - Metadata

---

## Task 7.8 — Sekme 5: Teknik Detaylar (Technical Details)
- [ ] `TechnicalMetadataPanel.tsx` component
- [ ] İki kolon layout:
  - Sol: Platform & Identifiers
    - Detected platform + confidence
    - txnId, callId, roomName, jid (MASKED)
    - messageId, UUID (MASKED)
  - Sağ: State Summary
    - PN state + evidence count
    - UI state + evidence count
    - Token state + evidence count
    - XMPP state + evidence count
    - Signaling state + evidence count
    - ICE state + evidence count
    - Media state + evidence count
    - Crash state + evidence count
    - Network state + evidence count
    - Termination state + evidence count
- [ ] Her state tıklanınca ilgili evidence'lar gösterilir
- [ ] Alt kısım: metadata
  - network type, DNS state, socket state
  - correlation confidence
  - context window
  - parser version (opsiyonel)

---

## Task 7.9 — Sekme 6: Aksiyon Planı (Action Plan)
- [ ] `ActionPlanPanel.tsx` component
- [ ] Classification'a göre otomatik aksiyon listesi
- [ ] Her aksiyon kartı:
  - **action_title** — büyük başlık
  - **who_should_check** — badge (Mobile Dev / Backend Dev / Network Team / Support / User)
  - **priority** — renk kodlu (critical/high/medium/low)
  - **explanation** — 1-2 cümle
  - **concrete_next_step** — somut adım
  - **related_evidence** — kanıt linkli
- [ ] Aksiyon listesi classification'a göre backend'den gelecek
- [ ] Backend: `backend/canonical/action_plan_generator.py`
  - Her classification için sabit aksiyon şablonları
  - Evidence ile ilişkilendirme

---

## Task 7.10 — Action Plan Generator (Backend)
- [ ] `backend/canonical/action_plan_generator.py` oluştur
- [ ] `generate_action_plan(classification, canonical_state, evidence_lines)` → List[ActionItem]
- [ ] Her classification için önceden tanımlanmış aksiyonlar (prompt'taki örnekler):
  - PN_NOT_RECEIVED → 4 aksiyon
  - PN_RECEIVED_UI_NOT_SHOWN → 4 aksiyon
  - TOKEN_DELAY → 3 aksiyon
  - XMPP_CONNECTION_FAILURE → 4 aksiyon
  - ICE_FAILURE → 4 aksiyon
  - MEDIA_FAILURE → 3 aksiyon
  - CLIENT_CRASH → 3 aksiyon
  - CALL_SUCCESS → 1 aksiyon (bilgi)
  - INSUFFICIENT_LOG_DATA → 2 aksiyon
  - vb.
- [ ] `ActionItem` modeli `models/schemas.py`'ye

---

## Task 7.11 — Sekme 7: Raw Log Context
- [ ] `RawLogContextViewer.tsx` component
- [ ] İlgili event'in etrafındaki log satırlarını göster
- [ ] Context window seçimi: ±30s / ±60s / ±120s
- [ ] Veya line number bazlı: ±20 satır / ±50 satır / ±100 satır
- [ ] Özellikler:
  - Search (arama kutusu)
  - Event type filter (checkbox)
  - Highlight (kategori bazlı renklendirme)
  - "Only evidence lines" toggle
  - "Show surrounding lines" toggle
  - "Copy masked line" butonu
- [ ] Highlight kategorileri ve renkleri:
  - PN → mor
  - TOKEN → turuncu
  - XMPP → mavi
  - CALL_UI / CALLKIT → yeşil
  - SIGNALING → cyan
  - ICE → kırmızı
  - MEDIA → pembe
  - NETWORK → gri
  - CRASH → koyu kırmızı
  - TERMINATION → siyah
- [ ] Backend endpoint gerekli: raw context döndüren (Task 7.12)

---

## Task 7.12 — Raw Context Backend Endpoint
- [ ] `GET /api/analysis/{analysis_id}/context` veya
- [ ] `POST /api/raw-context` (file + event_id + window_seconds)
- [ ] Dönüş: masked log satırları listesi
  - line_number, timestamp, masked_content, highlight_category, is_evidence
- [ ] Context window parametresi (30/60/120 saniye)
- [ ] PII masking uygulanmış olmalı

---

## Task 7.13 — Sekme 8: Rapor (Report) — UI Shell
- [ ] `ReportPanel.tsx` component
- [ ] 3 rapor tipi tab:
  1. Executive Summary
  2. Technical Report
  3. Evidence Report
- [ ] Her rapor alt-tab'ında:
  - Rapor içeriği (rendered markdown veya structured)
  - Export butonları: Markdown / JSON / CSV
- [ ] Export implementasyonu Aşama 10'da yapılacak
- [ ] Bu task sadece UI shell'i oluşturur

---

## Task 7.14 — AnalysisModeSelector Component
- [ ] `frontend/src/components/AnalysisModeSelector.tsx` oluştur
- [ ] 5 analiz modu:
  1. Otomatik kritik vaka taraması
  2. txnId ile analiz
  3. Zaman aralığı ile analiz
  4. Tüm çağrıları tara
  5. Tek dosya hızlı analiz
- [ ] Her mod için uygun input alanları göster/gizle
- [ ] Gelişmiş filtreler (collapse/expand):
  - txnId, callId, roomName
  - tarih başlangıç/bitiş
  - platform
  - event type

---

## Task 7.15 — EmptyAnalysisState Component
- [ ] `frontend/src/components/EmptyAnalysisState.tsx` oluştur
- [ ] Analiz sonucu yoksa gösterilecek
- [ ] Durumlara göre farklı mesajlar:
  - Dosya yüklenmedi → "Analiz başlatmak için log dosyası yükleyin"
  - Analiz çalışıyor → loading spinner
  - Sonuç yok → "Seçilen kriterlere uygun sonuç bulunamadı"
  - Hata → hata mesajı + retry butonu

---

## Task 7.16 — ParseWarningPanel Component
- [ ] `frontend/src/components/ParseWarningPanel.tsx` oluştur
- [ ] Parse uyarıları varsa göster (encoding, format, truncated lines)
- [ ] Security warnings varsa göster
- [ ] PII detected uyarısı
- [ ] Uyarı yoksa render etme

---

## Task 7.17 — api.ts Güncellemesi
- [ ] Frontend TypeScript interface'lerini backend response ile senkronize et
- [ ] Yeni interface'ler:
  - `EnrichedEvent`
  - `EvidenceLine`
  - `CanonicalAnalysisState`
  - `ConfidenceBreakdown`
  - `ConsistencyResult`
  - `ActionItem`
  - `UploadPreviewResponse`
  - `HighLevelTimelineStep`
- [ ] Mevcut interface'ler KORUNACAK, yeni alanlar optional

---

## Task 7.18 — Yeni Analiz Sayfası (/analysis/new)
- [ ] `frontend/src/app/analysis/new/page.tsx` oluştur
- [ ] Bileşenler:
  - Drag & drop upload (LogUploader reuse veya genişlet)
  - UploadPreviewCard (Aşama 2'den)
  - AnalysisModeSelector
  - "Analizi Başlat" butonu
  - Sonuç gelince → sonuç sayfasına yönlendir veya aynı sayfada göster
- [ ] Mevcut `page.tsx` KALACAK — yeni sayfa ek olarak

---

## Task 7.19 — Kullanıcı Dostu Hata & Boş Durum Mesajları (YENİ — Revizyon)
> **Sebep:** Mevcut hata mesajları teknik ("No VoIP call events detected"). SaaS uygulamasında bilmeyen kullanıcıya ne yapması gerektiğini GÖSTER.

- [ ] Tüm hata/boş durumları için kullanıcı dostu mesaj şablonları oluştur
- [ ] Mesaj sözlüğü (`frontend/src/lib/messages.ts`):
  - `NO_EVENTS`: "Yüklediğiniz dosyada çağrı verisi bulunamadı. Lütfen BiP uygulama loglarını içeren bir dosya yükleyin."
  - `TXN_NOT_FOUND`: "Bu txnId için çağrı verisi bulunamadı. txnId'yi kontrol edin veya zaman aralığını genişletin."
  - `FILE_CORRUPT`: "Dosya okunamadı. Dosya bozuk veya boş veri içeriyor. Lütfen BiP loglarını dışa aktararak tekrar deneyin."
  - `PARSE_FAILED`: "Dosya formatı tanınamadı. Desteklenen formatlar: BiP Android/iOS uygulama logları (.txt, .log)"
  - `PLATFORM_UNKNOWN`: "Platform algılanamadı. Lütfen BiP uygulamasından dışa aktarılmış log dosyası kullanın."
  - `MULTIPLE_CALLS`: "Birden fazla çağrı oturumu tespit edildi. Sonuçları txnId veya zaman aralığıyla filtreleyebilirsiniz."
  - `INSUFFICIENT_DATA`: "Bu çağrı için yeterli log verisi yok. Daha geniş bir zaman aralığı deneyin."
  - `ZIP_NO_VALID_FILES`: "Zip dosyasında desteklenen log dosyası bulunamadı. (.txt veya .log uzantılı dosyalar bekleniyor)"
  - `ANALYSIS_SUCCESS`: "Analiz tamamlandı! Sonuçları aşağıda görebilirsiniz."
- [ ] Her mesajın yanında ikon (✅, ⚠️, ❌, ℹ️) ve önerilen aksiyon
- [ ] Backend error kodlarını frontend mesajlarına map eden utility
- [ ] Mevcut teknik mesajlar KALACAK — kullanıcı dostu mesajlar ÜSTLERİNE eklenir

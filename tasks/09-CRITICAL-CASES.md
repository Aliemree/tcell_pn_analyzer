# Aşama 9 — Critical Cases & Otomatik Tarama

> **Amaç:** Zip veya büyük log dosyalarında otomatik olarak kritik vakaları tespit etmek, listelemek ve önceliklendirmek.

**Bağımlılık:** Aşama 4+5 tamamlanmış olmalı (Canonical State + Consistency)
**Dokunulacak dosyalar:** `main.py`, `models/schemas.py`, yeni modüller, frontend sayfaları

---

## Task 9.1 — Critical Case Kriterleri Tanımla
- [ ] `backend/canonical/critical_detector.py` oluştur
- [ ] Kritik vaka kriterleri:
  1. PN not found
  2. PN received but UI not shown
  3. Token missing
  4. Token delayed (>5s)
  5. XMPP timeout
  6. Repeated socket failure (3+ aynı session'da)
  7. Call unreachable
  8. ICE failed
  9. Media not established (ICE OK ama media yok)
  10. Crash detected
  11. Signaling completed but media missing
  12. CallKit shown but RINGING not sent
  13. Missed call with ambiguous PN status
- [ ] Her kriter için severity atama (critical/high/medium)

---

## Task 9.2 — Otomatik Tarama Endpoint
- [ ] `POST /api/scan-critical` endpoint ekle
- [ ] Input: file (txt/log/zip)
- [ ] Akış:
  1. Dosyayı parse et (zip ise extract)
  2. Tüm event'leri çıkar
  3. Session'lara böl
  4. Her session'ı analiz et (canonical state + classification)
  5. Kritik vakaları filtrele
- [ ] Response modeli: `CriticalScanResponse`
  - `total_sessions: int`
  - `critical_sessions: int`
  - `grouped_by_classification: dict` (classification → count)
  - `top_issues: List[str]` (en çok görülen 5 sorun)
  - `critical_cases: List[CriticalCase]`

---

## Task 9.3 — CriticalCase Modeli
- [ ] `models/schemas.py`'ye `CriticalCase` modeli ekle
- [ ] Alanlar:
  - `case_id: str`
  - `classification: str`
  - `severity: str`
  - `confidence: float`
  - `timestamp: str` (çağrı başlangıç zamanı)
  - `source_file: Optional[str]`
  - `identifiers: Optional[RelatedIdentifiers]`
  - `short_summary: str`
  - `evidence_count: int`
  - `canonical_state: Optional[CanonicalAnalysisState]` (opsiyonel, detay istendiyse)

---

## Task 9.4 — Tüm Çağrıları Tara Endpoint
- [ ] `POST /api/scan-all` endpoint ekle
- [ ] Input: file (txt/log/zip)
- [ ] Response: `FullScanResponse`
  - `detected_call_sessions: int`
  - `sessions: List[SessionSummary]` (her session için kısa özet)
  - `success_count: int`
  - `failure_count: int`
  - `success_failure_ratio: str`
  - `root_cause_distribution: dict` (classification → count)
  - `event_summary: dict` (event_type → count)

---

## Task 9.5 — SessionSummary Modeli
- [ ] `models/schemas.py`'ye `SessionSummary` modeli ekle
- [ ] Alanlar:
  - `session_id: str`
  - `start_time: Optional[str]`
  - `end_time: Optional[str]`
  - `event_count: int`
  - `classification: str`
  - `severity: str`
  - `confidence: float`
  - `identifiers: Optional[RelatedIdentifiers]`
  - `is_critical: bool`

---

## Task 9.6 — Dashboard Endpoint
- [ ] `GET /api/dashboard` endpoint ekle
- [ ] Response: `DashboardResponse`
  - `total_analyses: int`
  - `last_7_days_analyses: int`
  - `critical_cases_count: int`
  - `pn_problem_count: int`
  - `xmpp_problem_count: int`
  - `ice_media_problem_count: int`
  - `crash_count: int`
  - `average_confidence: float`
  - `recent_analyses: List[HistoryEntry]` (son 10)
  - `top_root_causes: List[dict]` (classification → count, top 5)
- [ ] SQLite history tablosundan aggregate query'ler

---

## Task 9.7 — Frontend Dashboard Sayfası
- [ ] `/dashboard/page.tsx` oluştur
- [ ] Kartlar (grid layout):
  - Toplam analiz
  - Son 7 gün
  - Kritik vakalar
  - PN sorunları
  - XMPP sorunları
  - ICE/Media sorunları
  - Crash sayısı
  - Ortalama güven skoru
- [ ] Listeler:
  - Son analizler tablosu (son 10)
  - En çok görülen root cause listesi
- [ ] İlk aşamada chart yok — kart ve tablo yeterli

---

## Task 9.8 — Frontend Critical Cases Sayfası
- [ ] `/cases/critical/page.tsx` oluştur
- [ ] `CriticalCasesTable.tsx` component
- [ ] Tablo kolonları:
  - Severity (renk kodlu)
  - Classification
  - Confidence
  - Platform
  - Timestamp
  - Source file
  - Identifiers (masked)
  - Summary (kısa)
  - Evidence count
  - "Detay aç" butonu
- [ ] Filtreler: severity, classification, platform
- [ ] Sıralama: severity (default), confidence, timestamp

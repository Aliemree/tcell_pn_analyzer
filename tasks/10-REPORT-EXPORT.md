# Aşama 10 — Report Export (MD/JSON/CSV)

> **Amaç:** Analiz sonuçlarını Markdown, JSON ve CSV formatlarında dışa aktarmak. PDF opsiyonel.

**Bağımlılık:** Aşama 7 ile paralel yapılabilir
**Dokunulacak dosyalar:** Yeni: `backend/report/`, frontend ReportPanel

---

## Task 10.1 — Report Generator Modülü
- [ ] `backend/report/` klasörü oluştur
- [ ] `backend/report/generator.py` — ana generator
- [ ] 3 rapor tipi:
  1. **Executive Summary** — teknik bilmeyen için
  2. **Technical Report** — mühendis için
  3. **Evidence Report** — kanıt odaklı

---

## Task 10.2 — Executive Summary Generator
- [ ] `backend/report/executive_summary.py` oluştur
- [ ] `generate_executive_summary(analysis_result)` → str (Markdown)
- [ ] İçerik:
  - Kısa özet (2-3 cümle)
  - Kullanıcı etkisi
  - Kök neden
  - Güven skoru
  - Kritik mi? (evet/hayır + açıklama)
  - Önerilen aksiyon (1-2 madde)
- [ ] Markdown formatında template

---

## Task 10.3 — Technical Report Generator
- [ ] `backend/report/technical_report.py` oluştur
- [ ] `generate_technical_report(analysis_result, canonical_state, evidence_lines)` → str (Markdown)
- [ ] İçerik:
  - Platform bilgisi
  - Identifiers (masked)
  - Timeline (high-level)
  - Root cause reasoning
  - Evidence list (tablo)
  - Missing evidence
  - Secondary issues
  - Metadata
  - Debugging next steps
- [ ] Markdown formatında detaylı template

---

## Task 10.4 — Evidence Report Generator
- [ ] `backend/report/evidence_report.py` oluştur
- [ ] `generate_evidence_report(evidence_lines)` → str (Markdown tablo) + CSV + JSON
- [ ] Her satır:
  - timestamp
  - source_file
  - line_number
  - event_type
  - raw_line_masked
  - explanation
- [ ] 3 format: Markdown tablo, JSON array, CSV

---

## Task 10.5 — Report Endpoints
- [ ] `GET /api/report/{analysis_id}/executive` → Markdown string
- [ ] `GET /api/report/{analysis_id}/technical` → Markdown string
- [ ] `GET /api/report/{analysis_id}/evidence?format=json|csv|md` → seçilen format
- [ ] `GET /api/report/{analysis_id}/full?format=json` → tüm analiz JSON export
- [ ] Her endpoint analysis_id ile history'den veri çeker
- [ ] Bulunamazsa 404

---

## Task 10.6 — Frontend Report Download
- [ ] ReportPanel.tsx'deki export butonlarını çalıştır
- [ ] "Markdown İndir" → .md dosyası download
- [ ] "JSON İndir" → .json dosyası download
- [ ] "CSV İndir" (sadece evidence) → .csv dosyası download
- [ ] Blob + URL.createObjectURL ile client-side download
- [ ] Dosya isimlendirme: `analysis_{id}_{type}_{date}.{ext}`

---

## Task 10.7 — PDF Export (Opsiyonel)
- [ ] Eğer kolay eklenebiliyorsa:
  - Markdown → HTML → PDF (html-pdf-node veya benzeri)
  - Veya frontend'de window.print() ile basit PDF
- [ ] Zorunlu değil — mevcut yapı bozulmadan eklenebiliyorsa yap
- [ ] Aksi halde "PDF export yakında eklenecek" placeholder butonu

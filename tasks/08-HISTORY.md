# Aşama 8 — History Detail & Genişletme

> **Amaç:** Mevcut history sistemini genişletmek, filtreleme eklemek ve history detail sayfası oluşturmak.

**Bağımlılık:** Aşama 7 ile paralel yapılabilir (sadece backend kısmı Aşama 6'ya bağlı)
**Dokunulacak dosyalar:** `storage/db.py`, `main.py`, `models/schemas.py`, frontend history sayfaları

---

## Task 8.1 — SQLite Schema Genişletme
- [ ] `storage/db.py`'de `analysis_history` tablosuna yeni kolonlar ekle
- [ ] Migration/safe-init mantığı: tablo varsa ALTER TABLE, yoksa CREATE TABLE
- [ ] Yeni kolonlar (tümü nullable):
  - `platform: TEXT`
  - `platform_confidence: REAL`
  - `severity: TEXT`
  - `confidence_score: REAL`
  - `pn_status: TEXT`
  - `root_cause: TEXT`
  - `file_name: TEXT`
  - `file_size: INTEGER`
  - `txn_id: TEXT` (zaten var mı kontrol et)
  - `call_id: TEXT`
  - `canonical_state_json: TEXT` (JSON string)
  - `evidence_count: INTEGER`
  - `consistency_warnings_json: TEXT`
  - `action_plan_json: TEXT`
  - `analysis_version: TEXT`
- [ ] Mevcut kolonlar DOKUNULMAYACAK

---

## Task 8.2 — History Save Genişletme
- [ ] Mevcut `save_to_history()` fonksiyonunu genişlet
- [ ] Yeni alanları kaydet (mevcut alanlar korunacak)
- [ ] canonical_state → JSON string olarak kaydet
- [ ] evidence_lines → count olarak kaydet (detay ayrı tablo olabilir ama ilk aşamada count yeterli)
- [ ] Geriye uyumlu: yeni alanlar yoksa eski kayıtlar hâlâ okunabilir

---

## Task 8.3 — History List Endpoint Genişletme
- [ ] Mevcut `GET /api/history` endpoint'ini genişlet
- [ ] Filtre parametreleri ekle (tümü optional):
  - `classification: str`
  - `severity: str`
  - `min_confidence: float`
  - `max_confidence: float`
  - `platform: str`
  - `file_name: str`
  - `txn_id: str`
  - `call_id: str`
  - `start_date: str`
  - `end_date: str`
  - `sort_by: str` (created_at, confidence_score, severity)
  - `sort_order: str` (asc, desc)
  - `limit: int` (default 50)
  - `offset: int` (default 0)
- [ ] Response'a `total_count` ekle (pagination)
- [ ] Mevcut response formatı KORUNACAK (eski frontend çalışmaya devam edecek)

---

## Task 8.4 — History Detail Endpoint GENİŞLETME
- [ ] **ÖNEMLİ:** `GET /api/history/{row_id}` ZATEN MEVCUT (main.py L483-488). Bu task mevcut endpoint'i GENİŞLETECEK, yeni endpoint EKLEMEYECEK.
- [ ] Mevcut response'a yeni alanlar ekle:
  - canonical_state (JSON parse edilmiş)
  - consistency_warnings
  - action_plan
  - evidence_count
  - analysis_version
  - uploaded file metadata (file_name, file_size, platform)
- [ ] Kayıt bulunamazsa 404 (mevcut davranışı kontrol et, gerekirse ekle)
- [ ] Mevcut response alanları KORUNACAK

---

## Task 8.5 — History Delete Endpoint
- [ ] `DELETE /api/history/{history_id}` endpoint ekle
- [ ] Soft delete veya hard delete (ilk aşamada hard delete OK)
- [ ] Başarılı → 200 + `{"deleted": true}`
- [ ] Bulunamazsa → 404

---

## Task 8.6 — Frontend History Sayfası Genişletme
- [ ] Mevcut `/history` sayfasını genişlet
- [ ] Filtre paneli ekle:
  - Classification dropdown
  - Severity dropdown
  - Confidence slider/range
  - Platform dropdown
  - Tarih aralığı
  - Arama (file_name, txn_id, call_id)
- [ ] Tablo genişletme:
  - Mevcut kolonlar + severity, confidence, pn_status, root_cause
  - Sıralama (kolon başlığına tıkla)
  - Sayfalama (pagination)
- [ ] Actions:
  - "Detay aç" → `/history/{id}`
  - "Rapor indir" → JSON export
  - "Sil" → confirmation + DELETE API

---

## Task 8.7 — History Detail Sayfası
- [ ] `/history/[id]/page.tsx` oluştur
- [ ] History detail endpoint'inden veri çek
- [ ] Önceki analiz sonucunu göster:
  - Özet kartları
  - Classification + severity + confidence
  - Timeline (kaydedildiyse)
  - Evidence (kaydedildiyse)
  - Summary + action plan
  - Uploaded file metadata
  - Analysis version + parser version
- [ ] "Tekrar analiz et" butonu (aynı dosya yoksa disabled)

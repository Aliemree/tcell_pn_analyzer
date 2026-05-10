# NP_AI VoIP Log Analyzer — Geliştirme Görev Planı

> **Temel Kural:** Mevcut çalışan yapı BOZULMAYACAK. Proje baştan yazılmayacak. Büyük mimari taşıma yok. Docker, PostgreSQL, auth, billing yok. Mevcut FastAPI + Next.js + SQLite yapısı üstüne kontrollü, geriye uyumlu, test edilebilir geliştirme yapılacak.

---

## Aşama Özeti

| # | Aşama | Dosya | Tahmini Task | Durum |
|---|-------|-------|-------------|-------|
| 1 | Mevcut Yapı Analizi (Kod Değiştirmeden) | [01-ANALIZ.md](01-ANALIZ.md) | 8 task | ✅ TAMAMLANDI |
| 2 | Zip Düzeltme & Preview Endpoint | [02-ZIP-PREVIEW.md](02-ZIP-PREVIEW.md) | 13 task | ⬜ |
| 3 | Evidence-Based Event Model | [03-EVIDENCE-MODEL.md](03-EVIDENCE-MODEL.md) | 10 task | ⬜ |
| 4 | Canonical Analysis State | [04-CANONICAL-STATE.md](04-CANONICAL-STATE.md) | 9 task | ⬜ |
| 5 | Consistency Checker | [05-CONSISTENCY.md](05-CONSISTENCY.md) | 8 task | ⬜ |
| 6 | Confidence Score Sistemi | [06-CONFIDENCE.md](06-CONFIDENCE.md) | 6 task | ⬜ |
| 7 | Frontend — Sonuç Detay Sayfası | [07-FRONTEND-RESULT.md](07-FRONTEND-RESULT.md) | 18 task | ⬜ |
| 8 | History Detail & Genişletme | [08-HISTORY.md](08-HISTORY.md) | 7 task | ⬜ |
| 9 | Critical Cases & Otomatik Tarama | [09-CRITICAL-CASES.md](09-CRITICAL-CASES.md) | 8 task | ⬜ |
| 10 | Report Export (MD/JSON/CSV) | [10-REPORT-EXPORT.md](10-REPORT-EXPORT.md) | 7 task | ⬜ |
| 11 | Testler | [11-TESTLER.md](11-TESTLER.md) | 12 task | ⬜ |
| 12 | README & Dokümantasyon | [12-README.md](12-README.md) | 4 task | ⬜ |
| — | Kısıtlar & Kodlama Kuralları | [KISITLAR.md](KISITLAR.md) | referans | 📌 |
| — | Yeni Sayfalar & Routing Planı | [SAYFA-PLANI.md](SAYFA-PLANI.md) | referans | 📌 |
| — | Classification & Rule Engine Referans | [CLASSIFICATION-REF.md](CLASSIFICATION-REF.md) | referans | 📌 |
| — | PII Masking Referans | [PII-MASKING-REF.md](PII-MASKING-REF.md) | referans | 📌 |
| — | Pattern Genişletme Referans | [PATTERN-REF.md](PATTERN-REF.md) | referans | 📌 |
| — | Revizyon Raporu (Nihai) | [REVIZYON-RAPORU.md](REVIZYON-RAPORU.md) | referans | 📌 |

---

## Toplam: ~112 task + 6 referans dosyası

## Bağımlılık Zinciri

```
Aşama 1 (analiz) ← ✅ TAMAMLANDI (REVIZYON-RAPORU.md)
    ↓
Aşama 2 (zip + preview + platform detection + null file handling)
    ↓
Aşama 3 (evidence model + line tracking + PII masking)
    ↓
Aşama 4 (canonical state + state classifier)  ←  Aşama 3'e bağlı
    ↓
Aşama 5 (consistency checker)  ←  Aşama 4'e bağlı
    ↓
Aşama 6 (confidence score)  ←  Aşama 5'e bağlı
    ↓
┌─────────────────────────────────────────────┐
│ Aşama 7 (frontend result detay)               │
│ Aşama 8 (history genişletme) ← PARALEL        │
│ Aşama 10 (report export)    ← PARALEL        │
└─────────────────────────────────────────────┘
    ↓
Aşama 9 (critical cases + scan + dashboard)  ←  Aşama 7 CriticalCasesTable'a bağlı
    ↓
Aşama 11 (testler)  ←  Tüm backend hazır olmalı
    ↓
Aşama 12 (README)   ←  En son
```

**Not:** Aşama 7, 8, 10 birbirinden bağımsız, paralel çalışılabilir. Aşama 9, Aşama 7'deki CriticalCasesTable component'ine bağlı.

## Başarı Kriterleri Checklist

- [ ] Mevcut uygulama açılmaya devam ediyor
- [ ] Mevcut analiz endpointleri bozulmadı
- [ ] `.txt`, `.log`, `.zip` destekleniyor
- [ ] `/api/analyze-case` zip ile çalışıyor
- [ ] Preview endpoint dosya özetini çıkarıyor
- [ ] Android/iOS platform detection çalışıyor
- [ ] Eventler source file + line number ile geliyor
- [ ] Her classification evidence ile destekleniyor
- [ ] Evidence yoksa high confidence verilmiyor
- [ ] PN status ve classification çelişmiyor
- [ ] Timeline iki seviyeli: high-level + raw events
- [ ] Teknik bilmeyen kullanıcı sonucu anlayabiliyor
- [ ] Teknik kullanıcı detayları inceleyebiliyor
- [ ] Hassas veriler maskeleniyor
- [ ] History detail çalışıyor
- [ ] Critical cases listeleniyor
- [ ] Markdown / JSON / CSV export çalışıyor
- [ ] Testler geçiyor
- [ ] README güncel
- [ ] Docker/PostgreSQL/auth/billing EKLENMEDİ

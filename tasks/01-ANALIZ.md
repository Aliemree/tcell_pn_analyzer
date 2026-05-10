# Aşama 1 — Mevcut Yapı Analizi (Kod Değiştirmeden)

> **Amaç:** Herhangi bir kod değişikliği yapmadan önce mevcut sistemi tam olarak anlamak, kırılgan noktaları tespit etmek ve güvenli değişiklik planı çıkarmak.

**Bağımlılık:** Yok (ilk aşama)
**Çıktı:** Yazılı analiz raporu — kod değişmez

---

## Task 1.1 — Mevcut Endpoint Envanteri
- [ ] `main.py`'deki tüm endpoint'leri listele
- [ ] Her endpoint'in URL, method, input parametreleri, response modeli
- [ ] Hangi endpoint'ler zip destekliyor, hangisi desteklemiyor
- [ ] Hangi endpoint'ler SQLite'a yazıyor
- [ ] Geriye uyumlu kalması gereken response alanları

**Çıktı formatı:**
```
| Endpoint | Method | Input | Response Model | Zip? | DB Write? |
```

---

## Task 1.2 — Mevcut Pydantic Model Envanteri
- [ ] `models/schemas.py`'deki tüm model ve enum'ları listele
- [ ] Her modelin alanları ve tipleri
- [ ] Frontend'in beklediği alanları `api.ts` ile çapraz kontrol et
- [ ] Bilinen eksik alanlar: `filters_applied`, `history_id`
- [ ] Hangi model genişletilecek, hangisine dokunulmayacak

---

## Task 1.3 — Mevcut Parser Akışı Analizi
- [ ] `parser/android.py` — kaç regex, hangi format'lar
- [ ] `parser/ios.py` — kaç regex, fallback mantığı
- [ ] `parser/` altındaki diğer dosyalar
- [ ] Platform detection ipuçları (dosya adı, timestamp formatı)
- [ ] Parser'ın döndürdüğü `ParsedLine` yapısı
- [ ] Line number tracking var mı yok mu

---

## Task 1.4 — Mevcut Event Engine Analizi
- [ ] `event_engine/engine.py` — kaç kural, kural yapısı
- [ ] First-match-wins davranışı doğrulanması
- [ ] Dedup mantığı ve exempt listesi
- [ ] Mevcut EventType enum kapsamı
- [ ] Hangi event tiplerine yeni pattern eklenecek
- [ ] `time_filter.py` varsa incelenecek

---

## Task 1.5 — Mevcut Analyzer Akışı (txn_analyzer + rule_engine)
- [ ] `txn_analyzer/analyzer.py` — sınıflandırma pipeline'ı (10 kademe)
- [ ] `rule_engine/rules.py` — 13 kural, öncelik sırası
- [ ] İkisi arasındaki fark ve ne zaman hangisi çağrılıyor
- [ ] Context window mantığı (±30s)
- [ ] PN inference mantığı
- [ ] Timeline üretim mantığı (max 15 event)

---

## Task 1.6 — Mevcut Sessionizer Analizi
- [ ] `sessionizer/sessionizer.py` — 4 faz mantığı
- [ ] callId > roomName > time clustering öncelik
- [ ] SESSION_GAP_SEC = 300
- [ ] Orphan session absorbe mantığı
- [ ] Sessionizer'ın çıktısı ne, kim tüketiyor

---

## Task 1.7 — Mevcut SQLite / Storage Analizi
- [ ] `storage/db.py` — tablo yapısı, init mantığı
- [ ] `analysis_history` tablosu kolonları
- [ ] WAL mode, auto-init
- [ ] Yeni tablo ekleme stratejisi (migration vs safe init)
- [ ] History endpoint'inin döndürdüğü veri

---

## Task 1.8 — Mevcut Frontend Yapısı Analizi
- [ ] `page.tsx` — state management, API çağrıları
- [ ] `TxnResult.tsx` — flow grid, hangi alanları okuyor
- [ ] `api.ts` — TypeScript interface'ler, backend uyumu
- [ ] `next.config.js` — proxy ayarı
- [ ] Mevcut route'lar: `/`, `/history`, başka var mı
- [ ] Kırılma riski: Hangi response alanları kaldırılırsa frontend bozulur

---

## Aşama 1 Sonucu

Bu aşama tamamlandığında elde edilecek:
1. Tüm endpoint, model, parser, engine, storage'ın yazılı envanteri
2. Frontend'in beklentileri ile backend response'larının uyum matrisi
3. "Dokunma" listesi — kesinlikle korunması gereken parçalar
4. "Güvenle genişlet" listesi — yeni alan/endpoint eklenebilir parçalar
5. "Dikkatli değiştir" listesi — değişirse kırılma riski olan parçalar
6. Bilinen buglar ve ilk düzeltme önerileri

# Kısıtlar & Kodlama Kuralları

> Bu dosya geliştirme süresince HER AŞAMADA referans alınacak kesin kurallardır.

---

## 🔴 YAPMAYACAKLARIN (Kesin)

| # | Kural |
|---|-------|
| K1 | Proje baştan yazılmayacak |
| K2 | Mevcut klasör yapısı gereksiz yere değiştirilmeyecek |
| K3 | Mevcut çalışan endpoint'ler bozulmayacak |
| K4 | Mevcut frontend sayfaları silinmeyecek |
| K5 | Mevcut SQLite tabanı korunacak — tablo drop yok |
| K6 | Mevcut `AnalysisResult`, `AnalyzeCaseResponse` vb. modeller kaldırılmayacak |
| K7 | Mevcut parser ve rule engine çöpe atılmayacak |
| K8 | Docker eklenmeyecek |
| K9 | PostgreSQL'e geçilmeyecek |
| K10 | Authentication, kullanıcı hesabı, organizasyon, ödeme, abonelik eklenmeyecek |
| K11 | Dosya silme yapılmayacak |
| K12 | Mevcut fonksiyon isimleri değiştirilmeyecek |
| K13 | LLM karar verici olarak kullanılmayacak (sadece metin üretimi için OK) |

---

## 🟢 YAPILACAKLARIN (Kodlama Talimatı)

| # | Kural |
|---|-------|
| Y1 | Her yeni alan Optional veya default değerli olacak |
| Y2 | Mevcut response yapısı korunacak — yeni alanlar eklenir |
| Y3 | Yeni tablolar gerekiyorsa SQLite içinde safe-init ile eklenecek |
| Y4 | Yeni helper fonksiyonlar eklenecek (mevcut düzenlenmeyecek) |
| Y5 | Hata mesajları kullanıcı dostu yazılacak |
| Y6 | Teknik detaylar ayrı alanlarda dönecek |
| Y7 | UI'da önce sade sonuç, detaylar sekmelerde |
| Y8 | Her teknik iddia evidence ile desteklenecek |
| Y9 | Raw log satırları varsayılan olarak maskelenmiş gösterilecek |
| Y10 | Test yazmadan classification davranışı değiştirilmeyecek |
| Y11 | Her aşamada küçük, kontrollü değişiklik yapılacak |
| Y12 | Gereksiz refactor yapılmayacak |
| Y13 | Büyük değişiklik gerekiyorsa önce mevcut davranış korunacak, sonra yeni davranış opsiyonel eklenecek |
| Y14 | Eğer mevcut fonksiyon/endpoint kullanılıyorsa response geriye uyumlu kalacak |
| Y15 | Arayüz SaaS kalitesinde, profesyonel görünecek |

---

## 🔒 Güvenlik Kuralları

| # | Kural |
|---|-------|
| S1 | Zip-slip açığı engellenecek (path traversal koruması) |
| S2 | Dosya boyutu limiti uygulanacak (50MB mevcut limit korunacak) |
| S3 | Dosya uzantı kontrolü: sadece .txt, .log, .zip |
| S4 | SQL parameterized queries kullanılacak (mevcut zaten güvenli) |
| S5 | PII maskeleme varsayılan olarak aktif |
| S6 | Raw log satırları UI'da varsayılan maskelenmiş |
| S7 | CORS politikası korunacak (localhost:3000/3001) |
| S8 | Dosya isimleri sanitize edilecek |

---

## 📐 Geriye Uyumluluk Kontrol Listesi

Her değişiklikten sonra kontrol et:

- [ ] `http://localhost:8000/health` → 200
- [ ] `POST /api/analyze` txt → mevcut response formatı aynı
- [ ] `POST /api/analyze-txn` txt + txnId → mevcut response formatı aynı
- [ ] `POST /api/analyze-case` txt → mevcut response formatı aynı
- [ ] `GET /api/history` → mevcut response formatı aynı
- [ ] Frontend http://localhost:3000 → açılıyor
- [ ] Mevcut analiz akışı çalışıyor
- [ ] Eski history kayıtları okunabiliyor

# Aşama 2 — Zip Düzeltme & Upload Preview

> **Amaç:** Zip dosya desteğini güvenli hale getirmek, `preview-upload` endpoint'i eklemek ve mevcut endpoint'lerin zip ile düzgün çalışmasını sağlamak.

**Bağımlılık:** Aşama 1 tamamlanmış olmalı
**Dokunulacak dosyalar:** `main.py`, `models/schemas.py`, yeni: `backend/utils/zip_handler.py`, `backend/utils/file_utils.py`

---

## Task 2.1 — Zip Handler Utility Oluştur
- [ ] `backend/utils/zip_handler.py` dosyası oluştur
- [ ] Güvenli zip extract fonksiyonu yaz
- [ ] Zip-slip koruması (path traversal engelleme)
- [ ] `__MACOSX`, `.DS_Store`, boş dosya, binary dosya filtreleme
- [ ] Sadece `.txt`, `.log` uzantılı dosyaları kabul et
- [ ] Dosya adı sanitization
- [ ] Bellek kontrolü — çok büyük dosyalarda boyut limiti
- [ ] Dönüş: `List[ExtractedFile]` (filename, content, size, is_supported)

---

## Task 2.2 — File Utilities Oluştur
- [ ] `backend/utils/file_utils.py` dosyası oluştur
- [ ] `detect_file_type(filename, content_bytes)` → txt/log/zip/unsupported
- [ ] `estimate_line_count(content)` → int
- [ ] `detect_encoding(content_bytes)` → str
- [ ] `sanitize_filename(name)` → str
- [ ] Mevcut `main.py`'deki dağınık file logic'i bu utility'ye taşı (kopyala, silme)

---

## Task 2.3 — Platform Detection Modülü
- [ ] `backend/utils/platform_detector.py` dosyası oluştur
- [ ] **ÖNEMLİ:** Mevcut `parser/log_parser.py`'deki `detect_platform()` fonksiyonu VAR. Yeni modül bu fonksiyonu GENİŞLETECEK, eski fonksiyon adapter olarak kalacak.
- [ ] Yeni fonksiyon: `detect_platform_detailed(content: str, filename: Optional[str] = None)` → `PlatformDetectionResult`
- [ ] **Dosya adından sinyal** (en güçlü):
  - `*_AndroidAppLogs*` → Android güçlü sinyal
  - `*_ApplicationLogs*` → iOS güçlü sinyal
- [ ] Android göstergeleri: BipFcmListenerService, XmppConnectionManager, P2PCallManager, JitsiViewModel, FirebaseMessaging, `YYYY-MM-DD HH:mm:ss.SSS` formatı
- [ ] iOS göstergeleri: `[CallModule]`, `[StateMachine]`, `[CallKitIntegration]`, `[CallKitProxy]`, pushRegistry, didReceiveIncomingPush, ReportNewIncomingCall, `[AppStateManager]`, `YYYY/MM/DD HH:mm:ss:SSS` formatı
- [ ] Platform enum: ANDROID, IOS, MIXED, UNKNOWN
- [ ] Confidence score (0-100) hesaplama
- [ ] Dönüş modeli: `PlatformDetectionResult(platform, confidence, matched_indicators, reason)`
- [ ] Mevcut `detect_platform()` → yeni fonksiyonu çağıran wrapper olarak güncelle (geriye uyumlu)

---

## Task 2.4 — Preview Upload Pydantic Modeli
- [ ] `models/schemas.py`'ye `UploadPreviewResponse` modeli ekle
- [ ] Alanlar:
  - uploaded_filename, file_type, is_zip
  - total_files_detected, supported_files_count, ignored_files_count
  - total_size_bytes, estimated_line_count
  - detected_platforms (list), platform_confidence
  - min_timestamp, max_timestamp
  - detected_txn_ids_count, detected_call_ids_count
  - detected_room_names_count, detected_jids_count
  - pn_related_lines_count, xmpp_related_lines_count
  - ice_related_lines_count, crash_related_lines_count
  - network_related_lines_count
  - possible_call_sessions_count, possible_critical_cases_count
  - parse_warnings: List[str], security_warnings: List[str]
  - pii_detected: bool
- [ ] Tüm yeni alanlar Optional veya default değerli

---

## Task 2.5 — Preview Scanner Fonksiyonu
- [ ] `backend/utils/preview_scanner.py` dosyası oluştur
- [ ] Dosya içeriğini hızlı tarama yaparak preview bilgilerini çıkar
- [ ] Tam parse YAPMAZ — sadece regex ile hızlı sayım
- [ ] txnId pattern: `txnId=...`, `txn_id=...`, `transactionId=...`
- [ ] callId pattern: `callId=...`, `call_id=...`
- [ ] roomName pattern: `roomName=...`, `room=...`
- [ ] jid pattern: `@conference.`, `@xmpp.`
- [ ] PN pattern: FCM, VoIP push, pushRegistry, onMessageReceived
- [ ] XMPP pattern: XMPP, connected, disconnect, bind
- [ ] ICE pattern: ICE, DTLS, WebRTC, candidate
- [ ] Crash pattern: crash, exception, fatal, ANR, Hermes
- [ ] Network pattern: LTE, 5G, WiFi, socket, DNS
- [ ] PII detection: telefon numarası regex, email regex, IP regex
- [ ] Min/max timestamp extraction (ilk ve son timestamp)

---

## Task 2.6 — POST /api/preview-upload Endpoint
- [ ] `main.py`'ye yeni endpoint ekle: `POST /api/preview-upload`
- [ ] File upload kabul et (UploadFile)
- [ ] Zip ise → zip_handler ile extract, her dosyayı tara
- [ ] Tek dosya ise → direkt tara
- [ ] Platform detection çağır
- [ ] Preview scanner çağır
- [ ] `UploadPreviewResponse` döndür
- [ ] Mevcut endpoint'lere DOKUNMA

---

## Task 2.7 — /api/analyze-case Zip Desteği Ekleme
- [ ] **NOT:** Bu bir bug fix değil, zip desteği hiç eklenmemiş. Mevcut kod `raw_data.decode("utf-8")` yapıyor — zip binary'si için başarısız olur.
- [ ] Zip dosyasını raw binary olarak al, `zip_handler` ile extract et
- [ ] Mevcut `extract_from_zip()` fonksiyonunu kullan + zip_handler güvenlik katmanı
- [ ] Zip içindeki her desteklenen dosyayı ayrı ayrı parse et
- [ ] Sonuçları birleştir (multi-file analysis)
- [ ] Geriye uyumlu response — eski alanlar korunacak

---

## Task 2.8 — /api/analyze-txn Zip Desteği Kontrolü
- [ ] Mevcut zip desteği varsa doğrula
- [ ] Yoksa zip_handler üzerinden ekle
- [ ] Zip içinden txnId araması yapabilmeli

---

## Task 2.9 — /api/analyze Zip Desteği Kontrolü
- [ ] Mevcut zip desteği varsa doğrula
- [ ] Yoksa zip_handler üzerinden ekle

---

## Task 2.10 — Hata Mesajları (No Event / Eksik Veri)
- [ ] Dosya okunamadı → anlaşılır mesaj
- [ ] Platform algılanamadı → anlaşılır mesaj
- [ ] txnId bulundu ama event yok → özel açıklama
- [ ] Hiç çağrı session bulunamadı → özel açıklama
- [ ] Çoklu olası çağrı bulundu → açıklama + alternatifler
- [ ] Her hata durumunu enum veya sabit string olarak tanımla

---

## Task 2.11 — Frontend Upload Preview Kartı
- [ ] `frontend/src/components/UploadPreviewCard.tsx` oluştur
- [ ] Preview endpoint'ini çağır
- [ ] Dosya bilgileri, platform, tarih aralığı göster
- [ ] Event sayıları kartlarda göster
- [ ] Parse uyarıları varsa göster
- [ ] PII uyarısı varsa göster
- [ ] "Analizi Başlat" butonu
- [ ] `page.tsx`'e entegre et (upload sonrası göster)

---

## Task 2.12 — Preview Endpoint Testi
- [ ] txt dosya upload → preview doğru dönüyor
- [ ] log dosya upload → preview doğru dönüyor
- [ ] zip dosya upload → preview doğru dönüyor (dosya sayısı, platform)
- [ ] Zip içinde __MACOSX, .DS_Store → ignored_files_count'ta
- [ ] Boş dosya → parse_warnings'da
- [ ] Binary dosya → ignored olmalı
- [ ] Platform detection → Android/iOS doğru algılanıyor
- [ ] NULL/bozuk dosya → parse_warnings'da uyarı

---

## Task 2.13 — Null/Corrupt File Handling (YENİ — Revizyon)
> **Sebep:** data/ klasöründeki 109 dosyanın 12'si tamamen NULL byte'lardan oluşuyor. Mevcut parser bunları sessizce geçiyor.

- [ ] `backend/utils/file_utils.py`'ye `is_null_or_corrupt(content_bytes: bytes) -> bool` ekle
  - Tüm byte'lar `\x00` ise → True
  - İlk 1024 byte'ın %90+'ı non-printable ise → True (binary dosya)
  - Boyut > 0 ama decode sonrası boş string → True
- [ ] Parser'larda null check: parse öncesi `is_null_or_corrupt()` kontrolü
- [ ] Zip içindeyse: null dosyayı atla, diğer dosyalara devam et
- [ ] Tek dosya ise: kullanıcıya anlaşılır hata mesajı:
  - _"Yüklediğiniz dosya okunamadı. Dosya bozuk veya boş veri içeriyor. Lütfen BiP uygulama loglarını dışa aktararak tekrar deneyin."_
- [ ] Preview endpoint'te: `parse_warnings` listesine "X dosya bozuk/okunamaz" bilgisi ekle
- [ ] `UploadPreviewResponse`'a `corrupted_files_count: int = 0` alanı ekle

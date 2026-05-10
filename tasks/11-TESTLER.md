# Aşama 11 — Testler

> **Amaç:** Tüm yeni ve mevcut modüller için güvenilir test suite oluşturmak. Analiz güvenilirliği test ile garanti altına alınacak.

**Bağımlılık:** Tüm backend aşamaları (2-6) tamamlanmış olmalı
**Dosya konumu:** `backend/tests/`

---

## Task 11.1 — Test Altyapısı Kurulumu
- [ ] `backend/tests/` klasörü oluştur
- [ ] `backend/tests/__init__.py`
- [ ] `backend/tests/conftest.py` — ortak fixture'lar
- [ ] `requirements.txt`'e pytest ekle (veya ayrı requirements-dev.txt)
- [ ] Örnek log fixture'ları: kısa Android log, kısa iOS log, zip dosyası
- [ ] `backend/tests/fixtures/` klasörü — test log dosyaları

---

## Task 11.2 — Parser Testleri
- [ ] `backend/tests/test_parser.py`
- [ ] Android timestamp parse → doğru format
- [ ] iOS timestamp parse → doğru format
- [ ] Mixed timestamp (slash format) → normalize
- [ ] Bozuk satır → ParsedLine döner, crash etmez
- [ ] Encoding hatası → graceful handling
- [ ] Line number tracking → doğru satır numarası
- [ ] Platform fallback: iOS parser başarısız → Android parser'a düş

---

## Task 11.3 — Zip Handler Testleri
- [ ] `backend/tests/test_zip_handler.py`
- [ ] Normal zip → dosyaları extract et
- [ ] __MACOSX, .DS_Store → ignore
- [ ] Binary dosya → ignore
- [ ] Desteklenmeyen uzantı → ignore
- [ ] Zip-slip attempt → engelle
- [ ] Boş zip → hata mesajı
- [ ] Çok büyük dosya → boyut limiti

---

## Task 11.4 — Platform Detection Testleri
- [ ] `backend/tests/test_platform_detection.py`
- [ ] Android log → platform=ANDROID, confidence>80
- [ ] iOS log → platform=IOS, confidence>80
- [ ] Mixed log → platform=MIXED
- [ ] Dosya adı "AndroidAppLogs" → Android indicator
- [ ] Dosya adı "ApplicationLogs" → iOS indicator
- [ ] İçerik: FCM → Android indicator
- [ ] İçerik: CallKit → iOS indicator
- [ ] Boş dosya → platform=UNKNOWN

---

## Task 11.5 — Event Engine Testleri
- [ ] `backend/tests/test_event_engine.py`
- [ ] Her ana event tipi için en az 1 test:
  - PN_RECEIVED, VOIP_PN → PN event match
  - CallKit incoming → CALLKIT_INCOMING match
  - TOKEN_READY, TOKEN_MISSING → token event match
  - XMPP_CONNECTED, XMPP_TIMEOUT → XMPP event match
  - RINGING → signaling event match
  - CALL_INITIATE, CALL_UNREACHABLE → call event match
  - ICE_CHECKING, ICE_CONNECTED, ICE_FAILED → ICE event match
  - MEDIA_ESTABLISHED → media event match
  - JS_CRASH → crash event match
  - NETWORK_INFO → network event match
- [ ] First-match-wins davranışı doğrulama
- [ ] Dedup davranışı doğrulama
- [ ] Pattern_name ve source info alanları test

---

## Task 11.6 — PII Masking Testleri
- [ ] `backend/tests/test_pii_masking.py`
- [ ] Telefon numarası maskeleme → USER_XXX
- [ ] callId maskeleme → CALL_XXX
- [ ] jid maskeleme → JID_XXX
- [ ] IP maskeleme → IP_XXX
- [ ] Deterministik: aynı değer → aynı maske
- [ ] Farklı değerler → farklı maskeler
- [ ] Mask map tutarlılığı (analiz boyunca aynı)

---

## Task 11.7 — Canonical State Testleri
- [ ] `backend/tests/test_canonical_state.py`
- [ ] PN_RECEIVED event varsa → pn_state=RECEIVED
- [ ] PN yok, downstream varsa → pn_state=INFERRED
- [ ] TOKEN_READY varsa → token_state=READY
- [ ] TOKEN_MISSING + TOKEN_READY → token_state=DELAYED
- [ ] XMPP_CONNECTED → xmpp_state=CONNECTED
- [ ] ICE_FAILED → ice_state=FAILED
- [ ] JS_CRASH → crash_state=CRASH_DETECTED
- [ ] Boş event listesi → tüm state UNKNOWN

---

## Task 11.8 — Classification Testleri
- [ ] `backend/tests/test_classification.py`
- [ ] PN_NOT_RECEIVED senaryosu → doğru classification
- [ ] PN_RECEIVED_UI_NOT_SHOWN senaryosu
- [ ] TOKEN_MISSING senaryosu
- [ ] TOKEN_DELAY senaryosu
- [ ] XMPP_CONNECTION_FAILURE senaryosu
- [ ] SIGNALING_FAILURE senaryosu
- [ ] ICE_FAILURE senaryosu
- [ ] MEDIA_FAILURE senaryosu
- [ ] CLIENT_CRASH senaryosu
- [ ] CALL_SUCCESS senaryosu
- [ ] INSUFFICIENT_LOG_DATA senaryosu (çok az event)

---

## Task 11.9 — Consistency Checker Testleri
- [ ] `backend/tests/test_consistency.py`
- [ ] pn_state=RECEIVED + classification=PN_NOT_RECEIVED → düzeltilmeli
- [ ] ui_state=SHOWN + classification=PN_RECEIVED_UI_NOT_SHOWN → düzeltilmeli
- [ ] token_state=READY + primary=TOKEN_MISSING → secondary'ye taşınmalı
- [ ] ice_state=CONNECTED + media_state=ESTABLISHED + classification=ICE_FAILURE → düzeltilmeli
- [ ] Evidence yok + confidence>60 → cap uygulanmalı
- [ ] CALL_SUCCESS + CALL_FAILED aynı anda → çelişki tespit
- [ ] Tutarlı sonuç → is_consistent=True

---

## Task 11.10 — Confidence Score Testleri
- [ ] `backend/tests/test_confidence.py`
- [ ] 0 evidence → max 50
- [ ] Tüm state UNKNOWN → max 20
- [ ] Zengin evidence + tutarlı state → 80+
- [ ] Consistency çelişki → max 60
- [ ] INSUFFICIENT_LOG_DATA → max 30

---

## Task 11.11 — API Endpoint Testleri
- [ ] `backend/tests/test_api.py`
- [ ] `POST /api/preview-upload` txt → 200 + doğru preview
- [ ] `POST /api/preview-upload` zip → 200 + dosya sayısı doğru
- [ ] `POST /api/analyze-case` txt → 200 + classification var
- [ ] `POST /api/analyze-case` zip → 200 + classification var
- [ ] `POST /api/analyze-case?txn_id=XXX` → found veya not found
- [ ] `POST /api/analyze-case` time range → session listesi
- [ ] `GET /api/history` → 200 + lista
- [ ] `GET /api/history/{id}` → 200 veya 404
- [ ] `DELETE /api/history/{id}` → 200 veya 404
- [ ] `POST /api/scan-critical` → 200 + critical cases
- [ ] `GET /api/dashboard` → 200 + istatistikler
- [ ] httpx veya TestClient kullan

---

## Task 11.12 — Frontend Temel Render Testleri
- [ ] React Testing Library veya basit smoke test
- [ ] UploadPreviewCard render → crash etmiyor
- [ ] ClassificationBadge render → doğru renk
- [ ] ConfidenceMeter render → doğru seviye
- [ ] EvidenceTable boş data → empty state
- [ ] HighLevelTimeline render → adımlar görünüyor
- [ ] İlk aşamada detaylı test şart değil — smoke test yeterli

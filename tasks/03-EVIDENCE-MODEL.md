# Aşama 3 — Evidence-Based Event Model

> **Amaç:** Mevcut event yapısını bozmadan, her event'e kaynak dosya, satır numarası, raw log satırı, eşleşen pattern ve güven bilgisi eklemek. Tüm analiz sonuçlarını kanıtlarla desteklemek.

**Bağımlılık:** Aşama 2 tamamlanmış olmalı
**Dokunulacak dosyalar:** `models/schemas.py`, `event_engine/engine.py`, `parser/android.py`, `parser/ios.py`, `txn_analyzer/analyzer.py`, `timeline/builder.py`

---

## Task 3.1 — EnrichedEvent Modeli Oluştur
- [ ] `models/schemas.py`'ye `EnrichedEvent` modeli ekle
- [ ] Mevcut event alanları korunacak (event_type, timestamp, description)
- [ ] Yeni alanlar (tümü Optional):
  - `id: str` (uuid)
  - `event_category: str` (PN, TOKEN, XMPP, SIGNALING, ICE, MEDIA, CRASH, NETWORK, CALL_STATE, APP_LIFECYCLE)
  - `source_file: Optional[str]`
  - `line_number: Optional[int]`
  - `raw_line_masked: Optional[str]`
  - `raw_line_hash: Optional[str]` (SHA256 ile orijinal satır hash'i)
  - `matched_pattern_name: Optional[str]`
  - `matched_pattern_confidence: Optional[float]`
  - `severity: str` (info, warning, error, critical) default="info"
  - `explanation: Optional[str]`
  - `metadata: Optional[dict]`
  - `related_identifiers: Optional[RelatedIdentifiers]`
  - `is_inferred: bool` default=False
  - `inference_reason: Optional[str]`

---

## Task 3.2 — RelatedIdentifiers Modeli
- [ ] `models/schemas.py`'ye `RelatedIdentifiers` modeli ekle
- [ ] Alanlar:
  - `txn_id: Optional[str]`
  - `call_id: Optional[str]`
  - `room_name: Optional[str]`
  - `jid: Optional[str]`
  - `message_id: Optional[str]`
  - `uuid: Optional[str]`

---

## Task 3.3 — EvidenceLine Modeli
- [ ] `models/schemas.py`'ye `EvidenceLine` modeli ekle
- [ ] Alanlar:
  - `evidence_id: str` (uuid)
  - `event_id: str` (EnrichedEvent.id referansı)
  - `importance: str` (critical, high, medium, low)
  - `timestamp: str`
  - `event_type: str`
  - `source_file: Optional[str]`
  - `line_number: Optional[int]`
  - `matched_pattern: Optional[str]`
  - `explanation: str`
  - `raw_line_masked: Optional[str]`
  - `category: str`

---

## Task 3.4 — Event Category Mapping
- [ ] `backend/utils/event_categories.py` oluştur
- [ ] Her EventType'ı bir category'ye map et:
  - PN: PN_RECEIVED, PN_DISPLAYED, VOIP_PN, VOIP_PN_IOS, MISSED_CALL_PN
  - APP_LIFECYCLE: APP_WAKE, APP_LAUNCH, WAKE_LOCK
  - TOKEN: TOKEN_READY, TOKEN_MISSING
  - XMPP: XMPP_CONNECTING, XMPP_CONNECTED, XMPP_PING, XMPP_ERROR, XMPP_TIMEOUT
  - CALL_SETUP: CALL_INITIATE, CALL_INCOMING, CALL_ACCEPT, CALL_ANSWERED, RINGING
  - SIGNALING: OFFER_SENT, OFFER_RECEIVED, ANSWER_RECEIVED, OFFER_ANSWERED, CONFERENCE_WILL_JOIN, CONFERENCE_JOINED, ROOM_JOINED
  - ICE: ICE_CHECKING, ICE_CONNECTED, ICE_FAILED, DTLS_SUCCESS, DTLS_FAILED
  - MEDIA: MEDIA_FLOWING, MEDIA_ESTABLISHED, P2P_ESTABLISHED
  - CALL_STATE: CALL_ACTIVE, CALL_TERMINATED, CALL_FAILED, CALL_MISSED, CALL_ERROR, CALL_UNREACHABLE, CALLKIT_INCOMING
  - TIMING: SETUP_TIME, ICE_TIMEOUT
  - NETWORK: GSM_ACTIVE, TRANSPORT_EMPTY, NETWORK_INFO
  - CRASH: JINGLE_TIMEOUT, JS_CRASH
- [ ] Severity default map: error event'leri → "error", success → "info", timeout → "warning"

---

## Task 3.5 — Parser'a Line Number Tracking Ekle
- [ ] `parser/android.py` → parse ederken her satırın line_number'ını kaydet
- [ ] `parser/ios.py` → parse ederken her satırın line_number'ını kaydet
- [ ] **ÖNEMLİ:** `ParsedLine` bir **dataclass** (Pydantic değil). Syntax:
  ```python
  @dataclass
  class ParsedLine:
      timestamp: str
      level: str
      tag: str
      message: str
      raw: str
      line_number: int = 0    # yeni
      source_file: str = ""   # yeni
  ```
- [ ] Mevcut 5 alanın sırası DEĞİŞMEMELİ — yeni alanlar sona default'lu eklenir
- [ ] Source file bilgisini parser'dan geçir
- [ ] **Mevcut parse davranışı değişmemeli** — sadece ekstra alan taşınıyor

---

## Task 3.6 — Event Engine'e Pattern Name & Source Info Ekle
- [ ] `event_engine/engine.py`'deki her kurala `pattern_name: str` ekle
- [ ] Kural match olduğunda pattern_name'i event'e taşı
- [ ] Match olan kuralın confidence'ını event'e taşı (varsayılan 0.9)
- [ ] Source file ve line_number bilgisini event'e aktar
- [ ] Raw line bilgisini event'e taşı (masked olacak — Task 3.8'de)
- [ ] **Mevcut RULES listesi yapısı korunacak** — sadece ek alan

---

## Task 3.7 — Identifier Extractor
- [ ] `backend/utils/identifier_extractor.py` oluştur
- [ ] Her log satırından identifier'ları çıkar:
  - txnId: `txnid:\s*(\S+)` veya iOS JSON: `"t":\s*"?([^"\s,]+)` — gerçek format: `txnid: TdmQ0JXa-5`
  - callId: `callId[=:\s]+(\S+)` — gerçek format: `callId: 7e44d260-f7ed-430c-80ec-85b35e9afabd`
  - roomName: `roomName[=\s]+(\S+)` — gerçek format: `roomName= 905012794285_9eaf44f0...`
  - jid: `(905\d{9}@tims\.turkcell\.com\.tr)` veya genel: `(\S+@\S+\.\S+)` — gerçek format: `905377029510@tims.turkcell.com.tr`
  - messageId: `messageId[=:\s]+(\S+)`
  - uuid: `([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})` (UUID v4)
- [ ] Dönüş: `RelatedIdentifiers` objesi
- [ ] Event engine match sırasında çağrılacak
- [ ] **NOT:** iOS'ta identifier'lar JSON message içinde olabilir: `{"t": "0iN37-131", ...}`

---

## Task 3.8 — PII Masking Utility
- [ ] `backend/utils/pii_masker.py` oluştur
- [ ] Deterministik maskeleme: Aynı değer → aynı maske (hash tabanlı)
- [ ] Maskelenecek tipler:
  - Telefon: `905\d{9}` → `USER_001`, `USER_002`, ...
  - **ÖNEMLİ:** Telefon jid içinde de geçer: `905377029510@tims.turkcell.com.tr`
  - **ÖNEMLİ:** iOS'ta Swift optional wrapper: `Caller: Optional("905377029510")`
  - callId → `CALL_001`
  - roomName → `ROOM_001`
  - jid → `JID_001`
  - txnId → `TXN_001`
  - IP: `\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}` → `IP_001`
  - token → `TOKEN_***`
  - email → `EMAIL_001`
  - deviceId → `DEVICE_001`
- [ ] `mask_line(raw_line, mask_map)` → masked line
- [ ] `MaskMap` sınıfı: analiz boyunca tutarlılık sağlar
- [ ] Raw line hash: `sha256(raw_line)` → debug için (geri dönülemez)
- [ ] Maskeleme sırası: önce telefon (jid içindeki dahil), sonra diğer identifier'lar

---

## Task 3.9 — Evidence Builder
- [ ] `backend/utils/evidence_builder.py` oluştur
- [ ] `build_evidence_lines(enriched_events, classification)` fonksiyonu
- [ ] Classification'a göre hangi event'ler evidence olarak seçilecek
- [ ] Importance atama kuralları:
  - Classification doğrudan destekleyen event → critical
  - İlişkili ama ikincil event → high
  - Bağlam sağlayan event → medium
  - Bilgi amaçlı event → low
- [ ] Evidence yoksa → classification `INSUFFICIENT_LOG_DATA` olmalı
- [ ] Dönüş: `List[EvidenceLine]`

---

## Task 3.10 — EnrichedEvent'leri Mevcut Pipeline'a Entegre Et
- [ ] `txn_analyzer/analyzer.py`'de event'leri `EnrichedEvent`'e dönüştür
- [ ] `rule_engine/rules.py`'de de aynı entegrasyon
- [ ] `timeline/builder.py`'de EnrichedEvent kullan
- [ ] Mevcut `TimelineEntry` → EnrichedEvent mapping (geriye uyumlu)
- [ ] `AnalyzeCaseResponse`'a yeni optional alanlar ekle:
  - `enriched_events: Optional[List[EnrichedEvent]]`
  - `evidence_lines: Optional[List[EvidenceLine]]`
- [ ] Eski alanlar (`timeline`, `flow`, `summary`) KORUNACAK

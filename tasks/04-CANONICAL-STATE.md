# Aşama 4 — Canonical Analysis State

> **Amaç:** Tüm analiz sonuçlarının tek bir tutarlı state objesi üzerinden üretilmesini sağlamak. Şu an dağınık olan pn_status, classification, flow gibi alanları tek bir kaynaktan türetmek.

**Bağımlılık:** Aşama 3 tamamlanmış olmalı (EnrichedEvent ve EvidenceLine hazır)
**Dokunulacak dosyalar:** `models/schemas.py`, yeni: `backend/canonical/state_builder.py`, `backend/canonical/state_classifier.py`

---

## Task 4.1 — State Enum'ları Tanımla
- [ ] `models/schemas.py`'ye aşağıdaki enum'ları ekle:
  - `PnState`: RECEIVED, INFERRED, NOT_FOUND, UNKNOWN
  - `UiState`: SHOWN, NOT_SHOWN, UNKNOWN
  - `TokenState`: READY, MISSING, DELAYED, UNKNOWN
  - `XmppState`: CONNECTED, DISCONNECTED, TIMEOUT, RECONNECTING, UNKNOWN
  > **REVİZYON:** `RECONNECTING` eklendi. Gerçek BiP loglarında VoIP PN sonrası XMPP disconnect → reconnect → authenticate akışı NORMAL davranıştır (2s içinde tamamlanır). Bu XMPP failure DEĞİL.
  - `SignalingState`: STARTED, RINGING_SENT, INITIATE_RECEIVED, FAILED, UNKNOWN
  - `IceState`: NOT_STARTED, CHECKING, CONNECTED, FAILED, DISCONNECTED, UNKNOWN
  - `MediaState`: ESTABLISHED, NOT_ESTABLISHED, FAILED, UNKNOWN
  - `CrashState`: CRASH_DETECTED, NO_CRASH, UNKNOWN
  - `NetworkState`: STABLE, CHANGED, SOCKET_FAILURE, DNS_FAILURE, UNKNOWN
  - `TerminationState`: USER_CANCEL, REMOTE_CANCEL, TIMEOUT, MISSED, UNREACHABLE, UNKNOWN
- [ ] Tümü `str, Enum` formatında (JSON serializable)

---

## Task 4.2 — CanonicalAnalysisState Modeli
- [ ] `models/schemas.py`'ye `CanonicalAnalysisState` modeli ekle
- [ ] Alanlar:
  - `analysis_id: str`
  - `platform: str`
  - `platform_confidence: float`
  - `time_range: Optional[dict]` (start, end)
  - `identifiers: Optional[RelatedIdentifiers]`
  - `pn_state: PnState` default=UNKNOWN
  - `ui_state: UiState` default=UNKNOWN
  - `token_state: TokenState` default=UNKNOWN
  - `xmpp_state: XmppState` default=UNKNOWN
  - `signaling_state: SignalingState` default=UNKNOWN
  - `ice_state: IceState` default=UNKNOWN
  - `media_state: MediaState` default=UNKNOWN
  - `crash_state: CrashState` default=UNKNOWN
  - `network_state: NetworkState` default=UNKNOWN
  - `termination_state: TerminationState` default=UNKNOWN
  - `evidence_map: dict` (state_field → List[evidence_id])
  - `missing_evidence: List[str]`
  - `conflicting_evidence: List[str]`
  - `confidence_score: float` default=0.0
- [ ] Tüm alanlar Optional veya default değerli

---

## Task 4.3 — State Builder Modülü
- [ ] `backend/canonical/state_builder.py` oluştur
- [ ] `build_canonical_state(enriched_events, platform_info)` → CanonicalAnalysisState
- [ ] Her state alanını EnrichedEvent listesinden türet:

### PN State Logic:
- PN_RECEIVED/VOIP_PN/VOIP_PN_IOS event varsa → RECEIVED
- PN event yok ama APP_WAKE + TOKEN_READY + XMPP_CONNECTED varsa → INFERRED
- Hiç sinyal yoksa → NOT_FOUND
- Yetersiz veri → UNKNOWN

### UI State Logic:
- CALLKIT_INCOMING/CALL_INCOMING event varsa → SHOWN
- PN gelmiş ama UI event yoksa → NOT_SHOWN
- Yeterli veri yoksa → UNKNOWN

### Token State Logic:
- TOKEN_READY varsa → READY
- TOKEN_MISSING varsa ve TOKEN_READY de sonra geliyorsa → DELAYED
- TOKEN_MISSING varsa ama TOKEN_READY yoksa → MISSING
- İkisi de yoksa → UNKNOWN

### XMPP State Logic:
- XMPP_CONNECTED varsa → CONNECTED
- XMPP_ERROR varsa → DISCONNECTED
- XMPP_TIMEOUT varsa → TIMEOUT
- **REVİZYON — RECONNECTING mantığı:**
  - XMPP disconnect + ardından reconnect attempt + authenticate başarılı → RECONNECTING (sonuç: CONNECTED)
  - Gerçek BiP akışı: VoIP PN → XMPP Disconnected → reconnect attempt #1 → socketDidConnect → didAuthenticate → Message received
  - Bu akış ~2 saniye sürer ve NORMAL davranıştır
  - Reconnect başarısız (timeout veya 3+ attempt) → DISCONNECTED
- Hiçbiri yoksa → UNKNOWN

### Signaling State Logic:
- CALL_INITIATE varsa → STARTED
- RINGING varsa → RINGING_SENT
- OFFER_SENT/OFFER_RECEIVED varsa → STARTED (en azından)
- CALL_UNREACHABLE varsa → FAILED
- Yoksa → UNKNOWN

### ICE State Logic:
- ICE_CONNECTED varsa → CONNECTED
- ICE_CHECKING varsa (ICE_CONNECTED yoksa) → CHECKING
- ICE_FAILED varsa → FAILED
- ICE_TIMEOUT varsa → FAILED
- Yoksa → NOT_STARTED

### Media State Logic:
- MEDIA_ESTABLISHED/MEDIA_FLOWING/P2P_ESTABLISHED varsa → ESTABLISHED
- Bu event'ler yoksa ama ICE bağlıysa → NOT_ESTABLISHED
- Yoksa → UNKNOWN

### Crash State Logic:
- JS_CRASH varsa → CRASH_DETECTED
- Crash pattern match varsa → CRASH_DETECTED
- Yoksa → NO_CRASH

### Network State Logic:
- NETWORK_INFO ile Wi-Fi↔LTE geçişi varsa → CHANGED
- TRANSPORT_EMPTY varsa → SOCKET_FAILURE
- GSM_ACTIVE varsa → CHANGED (conflict)
- Yoksa → STABLE (default assumption)

### Termination State Logic:
- CALL_TERMINATED + CALL_ACTIVE sonrası → USER_CANCEL
- CALL_MISSED varsa → MISSED
- CALL_UNREACHABLE varsa → UNREACHABLE
- CALL_TERMINATED timeout pattern ile → TIMEOUT
- Yoksa → UNKNOWN

---

## Task 4.4 — Evidence Map Oluşturma
- [ ] Her state değişikliğini hangi event(ler) destekliyorsa kaydet
- [ ] `evidence_map = {"pn_state": ["evt_001", "evt_003"], "token_state": ["evt_005"], ...}`
- [ ] Evidence olmayan state'ler için `missing_evidence` listesine ekle
- [ ] Çelişkili event'ler için `conflicting_evidence` listesine ekle

---

## Task 4.5 — State-Based Classifier
- [ ] `backend/canonical/state_classifier.py` oluştur
- [ ] `classify_from_state(canonical_state)` → ClassificationResult
- [ ] Öncelik sırasına göre classification belirle (prompt'taki 18 classification)
- [ ] Her classification için:
  - `classification: str`
  - `severity: str` (critical, high, medium, low, info)
  - `confidence_delta: float`
  - `evidence_ids: List[str]`
  - `explanation: str`
  - `missing_evidence: List[str]`
  - `secondary_issues: List[str]`
  - `why_this_result: str`
  - `why_not_other_results: dict` (classification → reason)
- [ ] Rule priority sırası (Task 4.6'da detay)

---

## Task 4.6 — Classification Priority Rules
- [ ] 18 rule'u sırayla uygula (ilk match eden kazanır, ama hepsi check edilir):
  1. INSUFFICIENT_LOG_DATA — çok az event
  2. CLIENT_CRASH — crash event var
  3. MICROPHONE_PERMISSION_FAILURE — permission event var
  4. PN_NOT_RECEIVED — pn_state=NOT_FOUND
  5. PN_RECEIVED_UI_NOT_SHOWN — pn_state=RECEIVED, ui_state=NOT_SHOWN
  6. TOKEN_MISSING — token_state=MISSING
  7. TOKEN_DELAY — token_state=DELAYED
  8. XMPP_CONNECTION_FAILURE — xmpp_state=DISCONNECTED/TIMEOUT
  9. SIGNALING_FAILURE — signaling_state=FAILED
  10. CALL_UNREACHABLE — termination_state=UNREACHABLE
  11. ICE_FAILURE — ice_state=FAILED
  12. MEDIA_FAILURE — media_state=FAILED/NOT_ESTABLISHED
  13. NETWORK_FAILURE — network_state=SOCKET_FAILURE/DNS_FAILURE
  14. GSM_CONFLICT — GSM_ACTIVE event var
  15. NORMAL_USER_TERMINATION — normal sonlanma
  16. CALL_SUCCESS — tüm state'ler OK
  17. UNKNOWN_FAILURE — belirlenemedi
  18. MULTIPLE_POSSIBLE_CAUSES — birden fazla eşit güçte neden

---

## Task 4.7 — Extended Classification Enum
- [ ] `models/schemas.py`'deki `Classification` enum'unu genişlet
- [ ] Yeni değerler ekle (mevcut değerler KALACAK):
  - PN_NOT_RECEIVED (mevcut PN_FAILURE'ın detaylı versiyonu)
  - PN_INFERRED_FROM_DOWNSTREAM_EVENTS
  - PN_RECEIVED_UI_NOT_SHOWN
  - PN_RECEIVED_SIGNALING_NOT_STARTED
  - XMPP_DISCONNECTED_DURING_CALL
  - SIGNALING_FAILURE
  - JINGLE_TIMEOUT (mevcut varsa kontrol et)
  - DNS_FAILURE
  - SOCKET_FAILURE
  - MICROPHONE_PERMISSION_FAILURE
  - BACKGROUND_RESTRICTION
  - INSUFFICIENT_LOG_DATA
  - NON_CALL_LOG
  - MULTIPLE_POSSIBLE_CAUSES
- [ ] Eski enum değerleri kaldırılmayacak — geriye uyumluluk

---

## Task 4.8 — Canonical State'i Pipeline'a Entegre Et
- [ ] `txn_analyzer/analyzer.py`'de canonical state builder'ı çağır
- [ ] Mevcut sınıflandırma mantığı korunacak (fallback olarak)
- [ ] Yeni canonical classifier opsiyonel olarak çalışacak
- [ ] `AnalyzeCaseResponse`'a ekle:
  - `canonical_state: Optional[CanonicalAnalysisState]`
- [ ] Mevcut `classification`, `root_cause`, `summary` alanları KORUNACAK

---

## Task 4.9 — User-Friendly & Technical Summary Generator
- [ ] `backend/canonical/summary_generator.py` oluştur
- [ ] `generate_user_summary(canonical_state, classification)` → str
  - Teknik bilmeyen kullanıcı için Türkçe/İngilizce açıklama
  - "Ne oldu?", "Sorun nerede?", "Ne yapılmalı?" formatında
- [ ] `generate_technical_summary(canonical_state, classification)` → str
  - Mühendis için detaylı teknik açıklama
- [ ] `generate_why_explanation(classification, canonical_state)` → dict
  - `why_this_result: str`
  - `why_not_other_results: dict`
- [ ] Template-based (LLM DEĞİL) — deterministik

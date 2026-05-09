# Backend Modül Referansı

## 1. Parser Katmanı (`parser/`)

### log_parser.py
- `detect_platform(content)` → "android" | "ios" (ilk 5000 karakter, heuristic scoring)
- `extract_from_zip(data: bytes)` → list[(filename, content)] — .txt/.log/.csv çıkarır
- `parse_log_content(content, platform?)` → (platform, list[ParsedLine])
  - iOS parser başarısızsa (%50+ boş timestamp) → Android parser'a fallback

### android_parser.py
- `ParsedLine` dataclass: timestamp, level, tag, message, raw
- 7 regex formatı sırasıyla denenir:
  1. `_LOGCAT_RE` — `MM-DD HH:MM:SS.mmm PID TID LEVEL Tag: message`
  2. `_SLASH_TS_RE` — `YYYY/MM/DD HH:mm:ss:SSS [Tag]: message`
  3. `_SLASH_SIMPLE_RE` — `YYYY/MM/DD HH:mm:ss:SSS message`
  4. `_BIP_ANDROID_RE` — `YYYY-MM-DD HH:MM:SS.mmm LEVEL Tag message`
  5. `_APP_RE` — `YYYY-MM-DD HH:MM:SS.mmm [LEVEL] Tag: message`
  6. `_ISO_TS_RE` — ISO 8601 format
  7. `_SIMPLE_TS_RE` — basit timestamp
  - Hiçbiri eşleşmezse → tag="UNKNOWN", level="U", timestamp="" ile döner

### ios_parser.py
- 3 format: `_OSLOG_RE`, `_NSLOG_RE`, `_XCODE_RE`
- ParsedLine android_parser'dan import edilir (paylaşılan dataclass)

---

## 2. Event Engine (`event_engine/`)

### engine.py
- `RULES: list[PatternRule]` — 124 derlenmiş regex kuralı
- Her kural: `(compiled_regex, EventType, Optional[metadata_extractor])`
- Pattern `tag + " " + message` birleşimine uygulanır
- **first-match-wins** — satır başına en fazla 1 event
- Dedup: aynı saniye + aynı event_type tekrarlanmaz (exempt: SETUP_TIME, CALL_TERMINATED, XMPP_CONNECTING, NETWORK_INFO, CALL_MISSED)
- `_extract_ids_from_line(msg)` — her event'e callId/roomName eklemeye çalışır
- Fonksiyon: `extract_events(parsed_lines) → list[LogEvent]`

### time_filter.py
- `filter_events_by_time(events, start_time?, end_time?) → list[LogEvent]`
- Timestamp parse edilemezse event **korunur** (drop edilmez)

---

## 3. TXN Analyzer (`txn_analyzer/analyzer.py`) — ANA MODÜL

### analyze_by_txn(content, txn_id, start_time?, end_time?) → dict

**Adımlar:**
1. txnId içeren tüm satırları bul
2. callId / roomName / jid çıkar (regex)
3. Zaman penceresi oluştur: txnId timestamps ±30s
4. Pencere içinde txnId + callId + VoIP tag eşleşen satırları topla
5. Parse → Event extraction
6. CallSession oluştur
7. PN tespiti (20+ pattern, txn_lines → context_lines → events sırasıyla)
8. Flow detection: `_detect_flow_status(events)` → dict
9. Timeline oluştur + T0'a göre delta hesapla + dedup + max 15 event
10. Sınıflandırma: `_classify_txn(flow, session)` → (classification, root_cause)
11. Secondary issues: `_detect_secondary_issues(flow)` → list[str]
12. Summary: `_generate_summary(...)` → Türkçe özet

### _classify_txn 10 Kademeli Pipeline:
1. PN_FAILURE — PN hiç gelmedi
2. CLIENT_CRASH — JS motor çökmesi (Hermes ReferenceError)
3. MEDIA_FAILURE — Jingle timeout / ICE timeout / ICE failed (medya yok)
4. TOKEN_DELAY — Token başta yoktu sonra geldi
5. TOKEN_RACE_CONDITION — Token hiç gelmedi
6. NETWORK_ISSUE — XMPP bağlanamadı
7. USER_NO_ANSWER — Çaldı ama cevaplanmadı
8. SUCCESS — Medya aktı
9. MEDIA_FAILURE — Cevaplandı ama medya yok (partial)
10. Fallback → rule_engine/rules.py classify()

### Event Correlation:
- PN bulunamazsa, 2+ downstream sinyal varsa PN "inferred" olarak işaretlenir
- Downstream sinyaller: xmpp_connected, sdp, ice, media, ringing, conference, call_answered, call_initiate

---

## 4. Sessionizer (`sessionizer/sessionizer.py`)

- `sessionize(events, platform) → list[CallSession]`
- 4 aşamalı gruplama:
  1. callId ile grupla
  2. roomName ile grupla
  3. Unkeyed event'leri zaman kümeleme (300s gap)
  4. Unkeyed grupları keyed session'larla zaman overlap'e göre merge
- Post-merge: Sadece termination event'i olan orphan session'lar önceki session'a absorbe edilir
- Overlapping keyed session'lar da merge edilir (callId + roomName aynı çağrıya ait olabilir)

---

## 5. Timeline Builder (`timeline/builder.py`)

- `build_timeline(session) → list[TimelineEntry]`
- Event'ler kronolojik sıralanır
- MEDIA_FLOWING dedup: ilk + her 5.'si
- XMPP_PING dedup: sadece ilk
- delta_ms = (event_ts - first_event_ts) millisaniye
- Description metadata ile zenginleştirilir (reason, call_type, timing vb.)

---

## 6. Rule Engine (`rule_engine/rules.py`)

- `classify(session) → (Classification, root_cause)`
- 13 kural, öncelik sırasıyla:
  1. CALL_SUCCESS — media + terminated normally
  2. CALL_SUCCESS — ICE connected + terminated
  3. CALL_MISSED — explicit missed/no_answer
  4. CALL_UNREACHABLE — explicit unreachable
  5. PN_FAILURE — no PN + missed call PN
  6. RACE_CONDITION — PN + token missing
  7. XMPP_FAILURE — XMPP timeout/error
  8. GSM_CONFLICT — GSM active + no media
  9. ICE_FAILURE — ICE failed
  10. DTLS_FAILURE — DTLS failed
  11. NETWORK_FAILURE — XMPP connected then errored
  12. TIMEOUT_FAILURE — partial setup stalled
  13. UNKNOWN_FAILURE — catch-all

---

## 7. AI Explainer (`ai_explainer/`)

### explainer.py
- `generate_explanation(result) → str` — İngilizce, template-based
- Faz faz açıklama: PN → App Wake → Token → XMPP → ICE → Media → Termination → Verdict

### report_generator.py
- `generate_structured_report(result) → str` — Markdown format
- Status field'ları (PN, Token, XMPP, ICE) hesaplayıp result nesnesine yazar
- Timeline'ı T+Xms notation ile formatlar

---

## 8. Storage (`storage/db.py`)

- SQLite, WAL modu, `analysis_results.db`
- Tablo: `analysis_history` (14 kolon)
- `save_result(...)` → row_id
- `get_history(limit)` → list[dict]
- `get_result_by_id(id)` → dict | None
- `init_db()` import sırasında otomatik çalışır

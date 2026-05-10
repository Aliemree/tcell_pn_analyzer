# Aşama 5 — Consistency Checker

> **Amaç:** Analiz sonuçlarındaki çelişkileri tespit etmek, otomatik düzeltmek veya uyarı üretmek. Güvenilir sonuç garanti altına alınacak.

**Bağımlılık:** Aşama 4 tamamlanmış olmalı (CanonicalAnalysisState hazır)
**Dokunulacak dosyalar:** Yeni: `backend/canonical/consistency_checker.py`, `models/schemas.py`

---

## Task 5.1 — ConsistencyResult Modeli
- [ ] `models/schemas.py`'ye `ConsistencyResult` modeli ekle
- [ ] Alanlar:
  - `is_consistent: bool`
  - `detected_conflicts: List[ConflictDetail]`
  - `auto_corrected_fields: List[AutoCorrection]`
  - `warnings: List[str]`
  - `final_safe_classification: str`

---

## Task 5.2 — ConflictDetail & AutoCorrection Modelleri
- [ ] `ConflictDetail` modeli:
  - `rule_id: str` (ör: "RULE_01")
  - `description: str`
  - `field_a: str` (çelişen alan 1)
  - `value_a: str`
  - `field_b: str` (çelişen alan 2)
  - `value_b: str`
  - `severity: str` (error, warning)
  - `resolution: str` (ne yapıldı/önerildi)
- [ ] `AutoCorrection` modeli:
  - `field: str`
  - `old_value: str`
  - `new_value: str`
  - `reason: str`

---

## Task 5.3 — 12 Consistency Rule Implementasyonu
- [ ] `backend/canonical/consistency_checker.py` oluştur
- [ ] `check_consistency(canonical_state, proposed_classification)` → ConsistencyResult

### Kurallar:

**RULE_01:** pn_state=RECEIVED → classification PN_NOT_RECEIVED olamaz
- Çelişki varsa → classification'ı override et, uyarı üret

**RULE_02:** pn_state=INFERRED → classification kesin dille "PN gelmedi" diyemez
- Çelişki varsa → summary'yi yumuşat, confidence düşür

**RULE_03:** ui_state=SHOWN → classification PN_RECEIVED_UI_NOT_SHOWN olamaz
- Çelişki varsa → classification'ı override et

**RULE_04:** token_state=READY → primary root cause TOKEN_MISSING olamaz
- Çelişki varsa → secondary issue'ya taşı

**RULE_05:** token_state=DELAYED → primary root cause TOKEN_DELAY olabilir ✓
- Bu bir validation (çelişki değil, doğrulama)

**RULE_06:** xmpp_state=CONNECTED → primary root cause XMPP_CONNECTION_FAILURE olamaz
- Ama sonradan disconnect varsa secondary issue olabilir

**RULE_07:** ice_state=CONNECTED + media_state=ESTABLISHED → ICE_FAILURE veya MEDIA_FAILURE primary olamaz
- Çelişki varsa → classification'ı override et

**RULE_08:** crash_state=CRASH_DETECTED ama crash timestamp çağrı zamanından uzaksa → primary cause olamaz
- Uzaklık threshold: 120 saniye (ayarlanabilir)
- Uzaksa → secondary issue'ya taşı

**RULE_09:** Evidence yoksa → confidence 60 üstüne çıkamaz
- evidence_map boşsa veya çok azsa → confidence cap

**RULE_10:** Sadece genel app log varsa ve çağrı event'i yoksa → INSUFFICIENT_LOG_DATA
- Çağrı event sayısı < 3 → yetersiz

**RULE_11:** Aynı analizde hem CALL_SUCCESS hem CALL_FAILED dönemez
- Çelişki varsa → evidence'a göre birini seç

**RULE_12:** CALL_MISSED varsa → PN/UI/token/kullanıcı davranışı ilişkisi açıklanmalı
- İlişki açıklaması yoksa → warning üret

---

## Task 5.4 — Auto-Correction Mantığı
- [ ] Çelişki tespit edildiğinde otomatik düzeltme yapılacak durumlar:
  - Classification override (RULE_01, 03, 07, 11)
  - Classification'ı secondary'ye taşıma (RULE_04, 06, 08)
  - Confidence cap (RULE_09)
  - Classification değiştirme (RULE_10)
- [ ] Her auto-correction kayıt altına alınacak (AutoCorrection listesine)
- [ ] Kullanıcıya "Bu sonuç tutarlılık kontrolünden geçti" bilgisi gösterilecek

---

## Task 5.5 — Consistency Checker'ı Pipeline'a Entegre Et
- [ ] `txn_analyzer/analyzer.py` veya `main.py`'de:
  1. Canonical state oluştur
  2. State-based classification yap
  3. Consistency check çalıştır
  4. Auto-correction uygula
  5. Final classification = consistency checker çıktısı
- [ ] `AnalyzeCaseResponse`'a ekle:
  - `consistency_warnings: Optional[List[str]]`
  - `is_consistent: Optional[bool]`
- [ ] Mevcut response alanları KORUNACAK

---

## Task 5.6 — Warning Message Generator
- [ ] Her çelişki için kullanıcı dostu uyarı mesajı üret
- [ ] Örnekler:
  - "PN alındı tespit edildi ancak önerilen classification PN eksikliği ile çelişiyor. Classification düzeltildi."
  - "Evidence yetersiz, güven skoru düşürüldü."
  - "Crash tespit edildi ancak çağrı zamanından uzak. İkincil sorun olarak işaretlendi."

---

## Task 5.7 — Consistency Testleri (Unit)
- [ ] Test: pn_state=RECEIVED + classification=PN_NOT_RECEIVED → düzeltilmeli
- [ ] Test: ui_state=SHOWN + classification=PN_RECEIVED_UI_NOT_SHOWN → düzeltilmeli
- [ ] Test: token_state=READY + primary=TOKEN_MISSING → secondary'ye taşınmalı
- [ ] Test: ice_state=CONNECTED + media_state=ESTABLISHED + classification=ICE_FAILURE → düzeltilmeli
- [ ] Test: evidence boş + confidence > 60 → cap uygulanmalı
- [ ] Test: CALL_SUCCESS + CALL_FAILED → çelişki tespit edilmeli
- [ ] Test: Tutarlı sonuç → is_consistent=True, boş conflict listesi

---

## Task 5.8 — ConsistencyWarningPanel Frontend Component
- [ ] `frontend/src/components/ConsistencyWarningPanel.tsx` oluştur
- [ ] Uyarı varsa sarı/turuncu banner göster
- [ ] Auto-correction yapıldıysa bilgi notu göster
- [ ] Çelişki detaylarını accordion/expand ile göster
- [ ] Uyarı yoksa component render etme (clean UI)

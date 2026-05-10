# Aşama 6 — Confidence Score Sistemi

> **Amaç:** Her analiz sonucuna 0-100 arası güven skoru vermek, skoru açıklamak ve evidence yokluğunda yüksek skor verilmesini engellemek.

**Bağımlılık:** Aşama 5 tamamlanmış olmalı (Consistency Checker hazır)
**Dokunulacak dosyalar:** Yeni: `backend/canonical/confidence_calculator.py`, `models/schemas.py`

---

## Task 6.1 — ConfidenceBreakdown Modeli
- [ ] `models/schemas.py`'ye `ConfidenceBreakdown` modeli ekle
- [ ] Alanlar:
  - `total_score: float` (0-100)
  - `evidence_score: float` — evidence sayısı ve kalitesi
  - `state_completeness_score: float` — kaç state UNKNOWN değil
  - `consistency_score: float` — çelişki yoksa tam puan
  - `pattern_match_score: float` — match edilen pattern'lerin güveni
  - `context_coverage_score: float` — context window doluluk oranı
  - `explanation: str` — insanca açıklama
  - `limiting_factors: List[str]` — skoru düşüren etkenler

---

## Task 6.2 — Confidence Calculator Fonksiyonu
- [ ] `backend/canonical/confidence_calculator.py` oluştur
- [ ] `calculate_confidence(canonical_state, evidence_lines, consistency_result)` → ConfidenceBreakdown
- [ ] Puanlama bileşenleri (toplam 100):

### Evidence Score (0-30 puan)
- 0 evidence → 0 puan
- 1-2 evidence → 10 puan
- 3-5 evidence → 20 puan
- 6+ evidence → 30 puan
- Critical importance evidence → ekstra bonus (+5)

### State Completeness (0-25 puan)
- 10 state alanı var, her bilinen state: +2.5 puan
- UNKNOWN olan her state: 0 puan
- Tüm state'ler biliniyor → 25 puan

### Consistency Score (0-20 puan)
- is_consistent=True → 20 puan
- Auto-correction yapıldı → 10 puan
- Çözülmemiş çelişki → 0 puan

### Pattern Match Score (0-15 puan)
- Ortalama pattern_confidence * 15
- Inference olan event'ler düşürücü etki

### Context Coverage (0-10 puan)
- Context window'da event yoğunluğu
- Boş context → 0
- Zengin context → 10

---

## Task 6.3 — Confidence Cap Kuralları
- [ ] Evidence yoksa → max 50
- [ ] Consistency checker çelişki bulduysa → max 60
- [ ] 3'ten az enriched event → max 40
- [ ] Tüm state'ler UNKNOWN → max 20
- [ ] INSUFFICIENT_LOG_DATA classification → max 30
- [ ] Inferred PN ama direkt PN yok → max 75

---

## Task 6.4 — Confidence Explanation Generator
- [ ] `generate_confidence_explanation(breakdown)` → str
- [ ] İnsanca açıklama üret:
  - Yüksek (80+): "Bu sonuç yüksek güvenle destekleniyor. N adet kanıt satırı, tutarlı state analizi ve güçlü pattern eşleşmeleri mevcut."
  - Orta (50-79): "Bu sonuç orta güvenle destekleniyor. Bazı kanıtlar mevcut ancak [eksikler] nedeniyle kesinlik sınırlı."
  - Düşük (0-49): "Bu sonuç düşük güvenle verilmiştir. [Sebep]. Ek log veya bilgi ile doğrulama önerilir."
- [ ] Limiting factors'ı listeye ekle

---

## Task 6.5 — Pipeline Entegrasyonu
- [ ] Confidence calculator'ı analiz pipeline'ına ekle:
  1. Canonical state oluştur
  2. Classification yap
  3. Consistency check
  4. **Confidence hesapla**
  5. Final response oluştur
- [ ] `AnalyzeCaseResponse`'a ekle:
  - `confidence_score: Optional[float]`
  - `confidence_breakdown: Optional[ConfidenceBreakdown]`
- [ ] Mevcut alanlar KORUNACAK

---

## Task 6.6 — Frontend ConfidenceMeter Component
- [ ] `frontend/src/components/ConfidenceMeter.tsx` oluştur
- [ ] Yuvarlak progress veya bar meter
- [ ] Renk skalası:
  - 80-100: Yeşil
  - 60-79: Sarı
  - 40-59: Turuncu
  - 0-39: Kırmızı
- [ ] Hover/click ile breakdown tooltip/modal
- [ ] Limiting factors listesi
- [ ] Skor açıklaması

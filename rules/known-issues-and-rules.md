# Bilinen Sorunlar, Gotchas & Kurallar

## 🔴 Kritik Bilinen Sorunlar

### 1. ~~AnalyzeCaseResponse Eksik Alanlar~~ — ✅ GEÇERSİZ
- `models/schemas.py` L197-201'de `filters_applied: Optional[dict] = None` ve `history_id: Optional[int] = None` **ZATEN TANIMLI**
- Bu sorun mevcut değil. Kod incelemesiyle doğrulandı (Revizyon Raporu — 2025)

### 2. CALL_ANSWERED Eksik
- `main.py` → `_CALL_INDICATOR_EVENTS` set'inde `EventType.CALL_ANSWERED` **yok**
- iOS çağrılarında `CXAnswerCallAction` ile `CALL_ANSWERED` event'i üretilir
- Bu event tek başına bir session'da varsa, session filtreden geçemez
- **Çözüm:** `_CALL_INDICATOR_EVENTS`'e `EventType.CALL_ANSWERED` ekle

---

## 🟡 Teknik Borçlar

### 3. _parse_ts() Kopyalanmış (DRY İhlali)
- Aynı fonksiyon 4 yerde var:
  - `event_engine/time_filter.py`
  - `sessionizer/sessionizer.py`
  - `timeline/builder.py`
  - `txn_analyzer/analyzer.py`
- Her biri farklı format listeleriyle — senkronizasyon riski var
- **Çözüm:** Tek bir `utils/timestamp.py` modülü oluştur

### 4. Test Yok
- 124 regex kuralı, 10 kademeli sınıflandırma, 7 parser formatı — HİÇ BİRİ test edilmiyor
- `examples/` klasöründe 5 örnek log var ama test framework'ü yok

### 5. Exception Handling Genel
- `main.py`'de `except Exception as e` ile tüm hatalar yakalanıp kullanıcıya string olarak döndürülüyor
- Stack trace loglanmıyor
- **Çözüm:** logging ekle, spesifik exception'lar yakala

---

## ⚠️ Dikkat Edilmesi Gereken Kurallar

### Parser Kuralları
- Android parser **her zaman** bir ParsedLine döner (worst case: tag=UNKNOWN, level=U, timestamp="")
- iOS parser başarısızlığı = %50+ boş timestamp → otomatik Android parser'a fallback
- Slash timestamp normalize: `YYYY/MM/DD HH:mm:ss:SSS` → `YYYY-MM-DD HH:mm:ss.SSS` (`:` → `.` millis ayırıcı)

### Event Engine Kuralları
- **first-match-wins**: Her satır en fazla 1 event üretir. Kural sırası önemli!
- Kurallar en spesifik → en genel sırasıyla yazılmalı
- Dedup: Aynı saniye + aynı event_type → sadece ilki alınır
- **Dedup exempt**: SETUP_TIME, CALL_TERMINATED, XMPP_CONNECTING, NETWORK_INFO, CALL_MISSED
- Pattern match: `tag + " " + message` birleşimine uygulanır (sadece message değil!)

### TXN Analyzer Kuralları
- Bağlam penceresi: ±30 saniye (CONTEXT_SEC = 30)
- PN inference: En az 2 downstream sinyal gerekli (tek sinyal yetmez)
- Timeline max 15 event (priority-based seçim, kronolojik sıra korunur)
- Timeline dedup: aynı event_type + aynı delta (10ms precision) → sadece ilki
- Sınıflandırma sırası KESİNLİKLE korunmalı (1→10 öncelik)

### Sessionizer Kuralları
- SESSION_GAP_SEC = 300 (5 dakika)
- callId > roomName > time clustering (öncelik sırası)
- Orphan termination session'ları önceki session'a absorbe edilir

### Frontend Kuralları
- API proxy: `/api/*` → `http://localhost:8000/api/*` (next.config.js rewrites)
- Dark theme renk değişkenleri: globals.css'de CSS custom properties
- Flow grid: TxnResult.tsx'de 10 hücrelik grid (2x5 veya 5x2 responsive)

---

## 🔐 Güvenlik Notları

- SQL: Parameterized queries ✅ (SQL injection güvenli)
- Dosya: Extension kontrolü var (.txt, .log, .zip) ama ZIP içi path traversal kontrolü eksik
- Boyut: 50MB limit uygulanmış
- CORS: Sadece localhost:3000/3001 → production'da güncellenmeli
- RegEx: 124 pattern var, karmaşık olanlar ReDoS riski taşıyabilir (şu an bounded görünüyor)

---

## 📝 Kod Yazım Kuralları (Gözlemlenen Konvansiyonlar)

- Backend: Python 3.13+, type hints kullanılıyor, `from __future__ import annotations` her dosyada
- `Optional[str]` yerine `str | None` de kullanılıyor (karışık)
- Dosya başlarında module docstring var
- Enum'lar `str, Enum` şeklinde tanımlanmış (JSON serializable)
- Frontend: TypeScript strict mode, "use client" direktifi component'lerde
- Tailwind CSS: Utility-first, CSS variables ile tema renkleri
- API yanıtları: snake_case (Python) → frontend'de de snake_case (TypeScript interface'ler backend'e uyumlu)

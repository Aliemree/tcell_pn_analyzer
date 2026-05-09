# Çalıştırma & Geliştirme Komutları

## Proje Kök Dizini
```
/Users/ali/Desktop/turkcell/NP_AI
```

## Backend Başlatma
```bash
cd /Users/ali/Desktop/turkcell/NP_AI
source venv/bin/activate
cd backend && uvicorn main:app --reload --port 8000
```

## Frontend Başlatma
```bash
cd /Users/ali/Desktop/turkcell/NP_AI/frontend
npm run dev    # → http://localhost:3000
```

## Backend Sağlık Kontrolü
```bash
curl http://localhost:8000/health
# → {"status":"ok","service":"NP_AI VoIP Log Analyzer"}
```

## Örnek API Çağrısı (txnId ile analiz)
```bash
curl -F "file=@data/905317649510_ApplicationLogs.txt" \
     "http://localhost:8000/api/analyze-case?txn_id=mn7Tk-10"
```

## Bağımlılık Yükleme
```bash
# Backend
cd /Users/ali/Desktop/turkcell/NP_AI
python3.13 -m venv venv
source venv/bin/activate
pip install -r backend/requirements.txt

# Frontend
cd /Users/ali/Desktop/turkcell/NP_AI/frontend
npm install
```

## Dosya Düzenleme Sırasında Dikkat

### Backend dosya değişikliği yapınca:
- uvicorn `--reload` ile çalışıyorsa otomatik restart eder
- `models/schemas.py` değişirse → tüm import eden modüller etkilenir
- `event_engine/engine.py`'ye kural eklenince → RULES listesine SIRALI eklenmeli (first-match-wins)

### Frontend dosya değişikliği yapınca:
- Next.js hot reload aktif
- `api.ts` interface değişirse → bağımlı component'ler güncellenmeli
- `next.config.js` değişirse → dev server restart gerekir

## Veritabanı
- Konum: `backend/analysis_results.db` (SQLite)
- Reset: `rm backend/analysis_results.db` → restart'ta otomatik yeniden oluşur
- Tablo: `analysis_history`

## Örnek Log Dosyaları
```
examples/
├── sample_gsm_conflict.txt     # GSM çakışması senaryosu
├── sample_ice_failure.txt      # ICE başarısızlık senaryosu
├── sample_race_condition.txt   # Token race condition senaryosu
├── sample_slash_timestamp.txt  # Slash timestamp format testi
└── sample_success_call.txt     # Başarılı çağrı senaryosu
```

## Gerçek Log Dosyaları (data/ — gitignore'da)
- `905XXXXXXXXX_AndroidAppLogs.txt` — Android logları
- `905XXXXXXXXX_ApplicationLogs.txt` — iOS/genel loglar
- 60+ dosya mevcut

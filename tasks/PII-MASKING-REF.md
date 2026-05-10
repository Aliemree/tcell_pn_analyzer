# PII Masking Referans

> Hassas verilerin deterministik maskeleme kuralları.

---

## Maskelenecek Veri Tipleri

| Tip | Örnek Pattern | Maske Formatı | Örnek |
|-----|--------------|---------------|-------|
| Telefon | `905\d{9}`, `\+90\d{10}` | USER_XXX | 905312191310 → USER_001 |
| MSISDN | `905\d{9}` | USER_XXX | (telefon ile aynı) |
| callId | callId=`(\S+)` | CALL_XXX | callId=abc123 → CALL_001 |
| roomName | roomName=`(\S+)` | ROOM_XXX | room=xyz → ROOM_001 |
| txnId | txnId=`(\S+)` | TXN_XXX | txnId=t6B3ppgy-14 → TXN_001 |
| jid | `\S+@\S+\.\S+` | JID_XXX | abc@conference.xmpp → JID_001 |
| messageId | messageId=`(\S+)` | MSG_XXX | messageId=m123 → MSG_001 |
| UUID | `[0-9a-f]{8}-...-[0-9a-f]{12}` | UUID_XXX | 550e8400-... → UUID_001 |
| IP adresi | `\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}` | IP_XXX | 10.20.30.40 → IP_001 |
| Token | token=`(\S+)`, Bearer `(\S+)` | TOKEN_*** | token=eyJ... → TOKEN_*** |
| Email | `\S+@\S+\.\S+` (non-JID) | EMAIL_XXX | ali@mail.com → EMAIL_001 |
| Device ID | deviceId=`(\S+)` | DEVICE_XXX | deviceId=abc → DEVICE_001 |

---

## Maskeleme Kuralları

1. **Deterministik:** Aynı orijinal değer, aynı analiz içinde her zaman aynı maskeyi alır
   - `905312191310` her yerde `USER_001`
   - İkinci farklı telefon → `USER_002`

2. **MaskMap sınıfı:**
   ```python
   class MaskMap:
       def __init__(self):
           self._maps = {
               "USER": {},
               "CALL": {},
               "ROOM": {},
               ...
           }
           self._counters = defaultdict(int)
       
       def mask(self, value: str, category: str) -> str:
           if value in self._maps[category]:
               return self._maps[category][value]
           self._counters[category] += 1
           masked = f"{category}_{self._counters[category]:03d}"
           self._maps[category][value] = masked
           return masked
   ```

3. **Raw line hash:** `sha256(raw_line)` → debug için (geri dönülemez)

4. **UI davranışı:**
   - Varsayılan: masked göster
   - "Raw göster" butonu OLMAYACAK (güvenlik)
   - Maskelenmiş değer kopyalanabilir

5. **Scope:** Maskeleme tek bir analiz scope'unda geçerli
   - Farklı analizlerde aynı telefon farklı maske alabilir
   - Bu kabul edilebilir (cross-analysis tracking gerekmez)

---

## Maskeleme Uygulanacak Alanlar

| Alan | Maskelenir mi? |
|------|---------------|
| EnrichedEvent.raw_line_masked | ✅ Evet |
| EvidenceLine.raw_line_masked | ✅ Evet |
| RelatedIdentifiers.txn_id | ✅ Evet |
| RelatedIdentifiers.call_id | ✅ Evet |
| RelatedIdentifiers.room_name | ✅ Evet |
| RelatedIdentifiers.jid | ✅ Evet |
| TechnicalMetadataPanel'deki identifier'lar | ✅ Evet |
| RawLogContextViewer satırları | ✅ Evet |
| Report export içindeki satırlar | ✅ Evet |
| API response'daki identifier'lar | ✅ Evet (UI identifier'ları masked) |
| Dosya adı | ⚠️ Kısmi (telefon numarası kısmı masked) |
| event_type, classification | ❌ Hayır (bunlar teknik terim) |
| timestamp | ❌ Hayır |
| description (üretilen metin) | ⚠️ İçinde identifier varsa masked |

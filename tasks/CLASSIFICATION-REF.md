# Classification & Rule Engine Referans

> Genişletilmiş classification sistemi ve rule engine öncelik sırası.

---

## Genişletilmiş Classification Değerleri (30 adet)

### Mevcut (KORUNACAK — eski enum değerleri silinmez)
| Classification | Kategori |
|---------------|----------|
| CALL_SUCCESS | Başarı |
| NORMAL_USER_TERMINATION | Başarı |
| PN_FAILURE | PN Sorunu |
| RACE_CONDITION | Token/PN |
| NETWORK_FAILURE | Ağ |
| GSM_CONFLICT | GSM |
| ICE_FAILURE | WebRTC |
| OFFER_FAILURE | Signaling |
| TIMEOUT_FAILURE | Timeout |
| UNKNOWN_FAILURE | Bilinmeyen |
| OFFER_TIMEOUT | Timeout |
| CALL_MISSED | Cevapsız |
| CALL_UNREACHABLE | Erişilemez |
| XMPP_FAILURE | XMPP |
| DTLS_FAILURE | WebRTC |
| MEDIA_FAILURE | Media |
| CLIENT_CRASH | Crash |
| TOKEN_DELAY | Token |

### Yeni Eklenenler
| Classification | Kategori | Açıklama |
|---------------|----------|----------|
| PN_NOT_RECEIVED | PN | PN hiç alınmadı |
| PN_INFERRED_FROM_DOWNSTREAM_EVENTS | PN | PN direkt yok ama downstream'den çıkarıldı |
| PN_RECEIVED_UI_NOT_SHOWN | PN | PN geldi ama UI açılmadı |
| PN_RECEIVED_SIGNALING_NOT_STARTED | PN | PN geldi ama signaling başlamadı |
| TOKEN_MISSING | Token | Token hiç hazır olmadı |
| XMPP_CONNECTION_FAILURE | XMPP | XMPP bağlanamadı |
| XMPP_DISCONNECTED_DURING_CALL | XMPP | Çağrı sırasında XMPP koptu |
| XMPP_TIMEOUT | XMPP | XMPP zaman aşımı |
| SIGNALING_FAILURE | Signaling | SDP/Jingle akışı başarısız |
| JINGLE_TIMEOUT | Signaling | Jingle IQ timeout |
| DNS_FAILURE | Ağ | DNS çözümlemesi başarısız |
| SOCKET_FAILURE | Ağ | Socket bağlantısı başarısız |
| MICROPHONE_PERMISSION_FAILURE | İzin | Mikrofon izni reddedildi |
| BACKGROUND_RESTRICTION | Sistem | Arka plan kısıtlaması |
| INSUFFICIENT_LOG_DATA | Veri | Yeterli log verisi yok |
| NON_CALL_LOG | Veri | Log çağrı ile ilgili değil |
| MULTIPLE_POSSIBLE_CAUSES | Belirsiz | Birden fazla eşit olası neden |

---

## Rule Engine Öncelik Sırası

| Sıra | Classification | State Koşulu |
|------|---------------|--------------|
| 1 | INSUFFICIENT_LOG_DATA | total_events < 3 |
| 2 | CLIENT_CRASH | crash_state=CRASH_DETECTED |
| 3 | MICROPHONE_PERMISSION_FAILURE | permission denied event var |
| 4 | PN_NOT_RECEIVED | pn_state=NOT_FOUND |
| 5 | PN_RECEIVED_UI_NOT_SHOWN | pn_state=RECEIVED, ui_state=NOT_SHOWN |
| 6 | TOKEN_MISSING | token_state=MISSING |
| 7 | TOKEN_DELAY | token_state=DELAYED |
| 8 | XMPP_CONNECTION_FAILURE | xmpp_state=DISCONNECTED/TIMEOUT |
| 9 | SIGNALING_FAILURE | signaling_state=FAILED |
| 10 | CALL_UNREACHABLE | termination_state=UNREACHABLE |
| 11 | ICE_FAILURE | ice_state=FAILED |
| 12 | MEDIA_FAILURE | media_state=FAILED/NOT_ESTABLISHED |
| 13 | NETWORK_FAILURE | network_state=SOCKET_FAILURE/DNS_FAILURE |
| 14 | GSM_CONFLICT | GSM_ACTIVE event var |
| 15 | NORMAL_USER_TERMINATION | normal sonlanma pattern |
| 16 | CALL_SUCCESS | tüm state'ler OK |
| 17 | UNKNOWN_FAILURE | belirlenemedi |
| 18 | MULTIPLE_POSSIBLE_CAUSES | 2+ eşit güçte neden |

---

## Her Classification İçin Üretilecek Bilgiler

```python
{
    "classification": str,
    "severity": str,            # critical / high / medium / low / info
    "user_friendly_title": str, # Türkçe/İngilizce kısa başlık
    "user_friendly_summary": str,
    "technical_summary": str,
    "primary_root_cause": str,
    "secondary_issues": List[str],
    "evidence_ids": List[str],
    "missing_evidence": List[str],
    "recommended_actions": List[ActionItem],
    "confidence_score": float,
    "why_this_result": str,
    "why_not_other_results": {
        "PN_NOT_RECEIVED": "Çünkü ...",
        "TOKEN_MISSING": "Çünkü ...",
        ...
    }
}
```

---

## Severity Mapping

| Severity | Classification Örnekleri |
|----------|------------------------|
| critical | CLIENT_CRASH, MICROPHONE_PERMISSION_FAILURE |
| high | PN_NOT_RECEIVED, TOKEN_MISSING, XMPP_CONNECTION_FAILURE, ICE_FAILURE |
| medium | TOKEN_DELAY, SIGNALING_FAILURE, MEDIA_FAILURE, NETWORK_FAILURE |
| low | GSM_CONFLICT, CALL_MISSED, CALL_UNREACHABLE |
| info | CALL_SUCCESS, NORMAL_USER_TERMINATION, INSUFFICIENT_LOG_DATA |

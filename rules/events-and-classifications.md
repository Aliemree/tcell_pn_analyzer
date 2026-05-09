# Event Tipleri & Sınıflandırma Haritası

## 49 Event Tipi (EventType Enum)

### Push Notification (5)
| Event | Açıklama | Platform |
|-------|----------|----------|
| PN_RECEIVED | FCM/APNs PN geldi | Both |
| PN_DISPLAYED | PN gösterildi | Both |
| VOIP_PN | VoIP çağrı PN'i | Android |
| MISSED_CALL_PN | Cevapsız çağrı PN'i | Android |
| VOIP_PN_IOS | iOS VoIP Push (PushKit) | iOS |

### App Lifecycle (3)
| Event | Açıklama |
|-------|----------|
| APP_WAKE | Uygulama uyandı |
| APP_LAUNCH | Uygulama başlatıldı |
| WAKE_LOCK | Wake lock alındı |

### Token (2)
| Event | Açıklama |
|-------|----------|
| TOKEN_READY | Auth token hazır |
| TOKEN_MISSING | Auth token yok ⚠️ |

### XMPP (5)
| Event | Açıklama |
|-------|----------|
| XMPP_CONNECTING | Bağlantı girişimi |
| XMPP_CONNECTED | Bağlantı kuruldu ✅ |
| XMPP_PING | Keepalive ping |
| XMPP_ERROR | Bağlantı hatası ❌ |
| XMPP_TIMEOUT | Bağlantı timeout ⏰ |

### Call Setup (5)
| Event | Açıklama |
|-------|----------|
| CALL_INITIATE | Çağrı başlatıldı (handleInitiate) |
| CALL_INCOMING | Gelen çağrı durumu |
| CALL_ACCEPT | Çağrı kabul edildi |
| CALL_ANSWERED | Çağrı cevaplandı (iOS CXAnswer) |
| RINGING | Çalma sinyali |

### Conference (3)
| Event | Açıklama |
|-------|----------|
| ROOM_JOINED | Odaya katılım |
| CONFERENCE_WILL_JOIN | Konferansa katılım başlıyor |
| CONFERENCE_JOINED | Konferansa katılım tamamlandı |

### Signaling / SDP (4)
| Event | Açıklama |
|-------|----------|
| OFFER_SENT | SDP offer gönderildi |
| OFFER_RECEIVED | SDP/ICE candidates alındı |
| ANSWER_RECEIVED | SDP answer alındı |
| OFFER_ANSWERED | Yerel answer oluşturuldu |

### ICE / DTLS (5)
| Event | Açıklama |
|-------|----------|
| ICE_CHECKING | ICE connectivity check |
| ICE_CONNECTED | ICE bağlantısı kuruldu ✅ |
| ICE_FAILED | ICE başarısız ❌ |
| DTLS_SUCCESS | DTLS handshake başarılı |
| DTLS_FAILED | DTLS başarısız ❌ |

### Media (3)
| Event | Açıklama |
|-------|----------|
| MEDIA_FLOWING | Medya akıyor |
| MEDIA_ESTABLISHED | Medya kuruldu (bidirectional) |
| P2P_ESTABLISHED | P2P bağlantı kuruldu |

### Call State (7)
| Event | Açıklama |
|-------|----------|
| CALL_ACTIVE | Çağrı aktif |
| CALL_TERMINATED | Çağrı sonlandı |
| CALL_FAILED | Çağrı başarısız |
| CALL_MISSED | Cevapsız çağrı |
| CALL_ERROR | Çağrı hatası |
| CALL_UNREACHABLE | Erişilemez |
| CALLKIT_INCOMING | iOS CallKit gelen çağrı |

### Timing & Network (5)
| Event | Açıklama |
|-------|----------|
| SETUP_TIME | Zamanlama ölçümü |
| ICE_TIMEOUT | ICE zaman aşımı |
| GSM_ACTIVE | GSM çağrısı aktif ⚠️ |
| TRANSPORT_EMPTY | Transport boş ⚠️ |
| NETWORK_INFO | Ağ tipi bilgisi |

### Advanced Errors (2)
| Event | Açıklama |
|-------|----------|
| JINGLE_TIMEOUT | Jingle IQ zaman aşımı |
| JS_CRASH | JavaScript motor çökmesi (Hermes) |

---

## 18 Standart Sınıflandırma (Classification Enum)

| Classification | Renk | Anlamı |
|---------------|------|--------|
| CALL_SUCCESS | 🟢 | Çağrı başarılı |
| NORMAL_USER_TERMINATION | 🟢 | Normal kapatma |
| PN_FAILURE | 🔴 | PN ulaşmadı |
| RACE_CONDITION | 🟠 | PN + Token eksik |
| NETWORK_FAILURE | 🔴 | Ağ hatası |
| GSM_CONFLICT | 🟡 | GSM çakışması |
| ICE_FAILURE | 🔴 | ICE başarısız |
| OFFER_FAILURE | 🔴 | SDP offer hatası |
| TIMEOUT_FAILURE | 🟠 | Zaman aşımı |
| UNKNOWN_FAILURE | ⚪ | Bilinmeyen hata |
| OFFER_TIMEOUT | 🟠 | SDP timeout |
| CALL_MISSED | 🟡 | Cevapsız çağrı |
| CALL_UNREACHABLE | 🔴 | Erişilemez |
| XMPP_FAILURE | 🔴 | XMPP hatası |
| DTLS_FAILURE | 🔴 | DTLS hatası |
| MEDIA_FAILURE | 🔴 | Medya kurulamadı |
| CLIENT_CRASH | 🔴 | İstemci çökmesi |
| TOKEN_DELAY | 🟡 | Token gecikmesi |

## TXN-Specific Sınıflandırmalar (rule_engine'de yok, sadece txn_analyzer'da)

| Classification | Anlamı |
|---------------|--------|
| SUCCESS | Çağrı başarılı (TXN modu) |
| USER_NO_ANSWER | Çaldı ama cevaplanmadı |
| TOKEN_RACE_CONDITION | Token hiç gelmedi |
| NETWORK_ISSUE | XMPP bağlanamadı |
| MEDIA_FAILURE | Medya kurulamadı (TXN modu) |
| CLIENT_CRASH | JS motor çökmesi (TXN modu) |
| TOKEN_DELAY | Token gecikmesi (TXN modu) |

---

## VoIP Çağrı Akış Sırası (Beklenen Normal Akış)

```
PN_RECEIVED / VOIP_PN
    ↓
APP_WAKE / APP_LAUNCH
    ↓
TOKEN_READY
    ↓
XMPP_CONNECTED
    ↓
CALL_INITIATE / CALL_INCOMING
    ↓
RINGING
    ↓
CALL_ACCEPT / CALL_ANSWERED
    ↓
CONFERENCE_JOINED
    ↓
OFFER_SENT → OFFER_RECEIVED → ANSWER_RECEIVED
    ↓
ICE_CHECKING → ICE_CONNECTED
    ↓
DTLS_SUCCESS
    ↓
MEDIA_ESTABLISHED / P2P_ESTABLISHED
    ↓
MEDIA_FLOWING (sürekli)
    ↓
CALL_TERMINATED (normal)
```

## Flow Status Dict Yapısı (_detect_flow_status çıktısı)
```python
{
    "pn_received": bool,       # PN geldi mi (direkt veya inferred)
    "app_wake": bool,          # Uygulama uyandı mı
    "token_ready": bool,       # Token hazır mı
    "token_missing": bool,     # Token eksik miydi
    "token_delayed": bool,     # Token önce yok sonra geldi mi
    "xmpp_connected": bool,    # XMPP bağlandı mı
    "xmpp_error": bool,        # XMPP hata var mı
    "ice_connected": bool,     # ICE bağlandı mı
    "ice_failed": bool,        # ICE başarısız mı
    "ice_checking": bool,      # ICE check ediliyor mu
    "ice_timeout": bool,       # ICE timeout mu
    "media_active": bool,      # Medya akıyor mu
    "ringing": bool,           # Çaldı mı
    "call_answered": bool,     # Cevaplandı mı
    "call_terminated": bool,   # Sonlandı mı
    "call_missed": bool,       # Cevapsız mı
    "conference_joined": bool, # Konferansa katıldı mı
    "call_initiate": bool,     # Çağrı başlatıldı mı
    "jingle_timeout": bool,    # Jingle IQ timeout mu
    "js_crash": bool,          # JS crash var mı
    "sdp_answer": bool,        # SDP answer var mı
    "sdp_offer": bool,         # SDP offer var mı
}
```

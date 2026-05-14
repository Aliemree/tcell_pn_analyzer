"""
Action Plan Generator — produces recommended actions based on classification.

Each classification maps to a set of template-based action items with
responsible team assignments and priority levels.
"""

from __future__ import annotations

from models.schemas import ActionItem, CanonicalAnalysisState


_ACTION_TEMPLATES: dict[str, list[dict]] = {
    "PN_FAILURE": [
        {"title": "FCM/APNs Token Geçerliliğini Kontrol Et", "who": "Backend Dev", "priority": "critical",
         "explanation": "Push notification cihaza ulaşmamış. Token'ın süresi dolmuş veya geçersiz olabilir.",
         "step": "Backend push servisinde ilgili cihaz token'ını ve son delivery durumunu kontrol edin."},
        {"title": "Cihaz Bağlantı Durumunu İncele", "who": "Mobile Dev", "priority": "high",
         "explanation": "Cihaz ağ bağlantısı yoksa PN alınamaz.",
         "step": "Kullanıcının o anki ağ durumunu (WiFi/LTE) ve pil tasarrufu modunu kontrol edin."},
        {"title": "PN Servis Sağlık Durumunu Kontrol Et", "who": "Backend Dev", "priority": "high",
         "explanation": "FCM/APNs servisi ile bağlantı problemi olabilir.",
         "step": "Push servis dashboard'larında delivery rate ve error rate'leri inceleyin."},
        {"title": "Uygulama Arkaplan Kısıtlamalarını İncele", "who": "Mobile Dev", "priority": "medium",
         "explanation": "Android'de pil optimizasyonu PN'leri engelleyebilir.",
         "step": "Cihazda uygulama pil ayarlarını ve Doze mode whitelist'ini kontrol edin."},
    ],
    "RACE_CONDITION": [
        {"title": "Token Senkronizasyon Zamanlamasını İncele", "who": "Mobile Dev", "priority": "critical",
         "explanation": "PN geldiğinde token henüz hazır değildi. Senkronizasyon sorunu.",
         "step": "VoipPnFetcher'daki token check zamanlamasını ve fallback mekanizmasını gözden geçirin."},
        {"title": "Token Refresh Süresini Ölç", "who": "Mobile Dev", "priority": "high",
         "explanation": "Token refresh çok yavaş olabilir.",
         "step": "Token refresh süresi 5 saniyeyi aşıyorsa timeout/retry stratejisini güncelleyin."},
        {"title": "Fallback Mekanizmasını Doğrula", "who": "Mobile Dev", "priority": "medium",
         "explanation": "Token yoksa alternatif akış devreye girmeli.",
         "step": "Token null olduğunda XMPP üzerinden initiate fallback'inin çalıştığını doğrulayın."},
    ],
    "TOKEN_DELAY": [
        {"title": "Token Gecikme Süresini Ölç ve İyileştir", "who": "Mobile Dev", "priority": "high",
         "explanation": "Token alındı ancak gecikmeli. Bu sırada çağrı başlatılamadı.",
         "step": "Token hazır olma süresini loglardan çıkarın, 3 saniye üstü gecikme kabul edilemez."},
        {"title": "Preemptive Token Fetch Ekle", "who": "Mobile Dev", "priority": "medium",
         "explanation": "PN gelmeden önce token'ı proaktif olarak hazır bulundurmak gerekli.",
         "step": "App foreground'da token'ı periyodik olarak refresh eden mekanizma ekleyin."},
    ],
    "XMPP_FAILURE": [
        {"title": "XMPP Sunucu Erişilebilirliğini Kontrol Et", "who": "Backend Dev", "priority": "critical",
         "explanation": "XMPP bağlantısı kurulamadı. Sunucu erişilemez olabilir.",
         "step": "XMPP sunucu loglarını ve uptime metriklerini kontrol edin."},
        {"title": "DNS Çözümleme Durumunu İncele", "who": "Network Team", "priority": "high",
         "explanation": "DNS sorunu XMPP bağlantısını engelleyebilir.",
         "step": "Cihazdan XMPP sunucu DNS sorgusunu test edin."},
        {"title": "TLS/SSL Sertifika Geçerliliğini Kontrol Et", "who": "Backend Dev", "priority": "medium",
         "explanation": "Sertifika süresi dolmuş olabilir.",
         "step": "XMPP sunucu SSL sertifika son kullanma tarihini kontrol edin."},
        {"title": "Cihaz Ağ Kısıtlamalarını İncele", "who": "Mobile Dev", "priority": "medium",
         "explanation": "Firewall veya proxy XMPP portunu engelliyor olabilir.",
         "step": "Port 5222/5223 erişilebilirliğini farklı ağlardan test edin."},
    ],
    "ICE_FAILURE": [
        {"title": "TURN/STUN Sunucu Erişimini Kontrol Et", "who": "Backend Dev", "priority": "critical",
         "explanation": "ICE bağlantısı kurulamadı. TURN/STUN sunucu erişilemez olabilir.",
         "step": "TURN sunucu loglarında authentication ve relay allocation hatalarını inceleyin."},
        {"title": "NAT Traversal Durumunu İncele", "who": "Network Team", "priority": "high",
         "explanation": "Simetrik NAT arkasında ICE bağlantısı başarısız olabilir.",
         "step": "Cihaz NAT tipini belirleyin ve TURN relay zorunluluğunu değerlendirin."},
        {"title": "ICE Candidate Toplama Süresini İncele", "who": "Mobile Dev", "priority": "medium",
         "explanation": "ICE candidate'ler toplanıp paylaşılamamış olabilir.",
         "step": "ICE gathering süresini ve candidate exchange tamamlanma durumunu kontrol edin."},
        {"title": "Firewall Kurallarını Gözden Geçir", "who": "Network Team", "priority": "medium",
         "explanation": "UDP portları engellenmiş olabilir.",
         "step": "UDP 3478, 49152-65535 port aralığının açık olduğunu doğrulayın."},
    ],
    "MEDIA_FAILURE": [
        {"title": "Codec Uyumluluğunu Kontrol Et", "who": "Mobile Dev", "priority": "high",
         "explanation": "ICE başarılı ama media akışı kurulamadı. Codec uyumsuzluğu olabilir.",
         "step": "SDP offer/answer'daki codec listelerini karşılaştırın."},
        {"title": "SRTP/DTLS Handshake Durumunu İncele", "who": "Mobile Dev", "priority": "high",
         "explanation": "Medya şifreleme handshake başarısız olmuş olabilir.",
         "step": "DTLS handshake loglarını ve sertifika exchange durumunu kontrol edin."},
        {"title": "Bant Genişliğini Değerlendir", "who": "Network Team", "priority": "medium",
         "explanation": "Yetersiz bant genişliği media kurulumunu engelleyebilir.",
         "step": "O anki ağ hızını ve packet loss oranını inceleyin."},
    ],
    "NETWORK_FAILURE": [
        {"title": "Ağ Geçiş Durumunu İncele", "who": "Network Team", "priority": "high",
         "explanation": "Ağ bağlantısı kesilmiş veya değişmiş.",
         "step": "WiFi↔LTE geçişi, sinyal kaybı veya DNS hatası olup olmadığını kontrol edin."},
        {"title": "Socket Bağlantı Hatalarını İncele", "who": "Mobile Dev", "priority": "high",
         "explanation": "TCP/UDP soket bağlantısı başarısız olmuş olabilir.",
         "step": "Socket error loglarını ve reconnection attempt'lerini inceleyin."},
    ],
    "CLIENT_CRASH": [
        {"title": "Crash Log'larını İncele", "who": "Mobile Dev", "priority": "critical",
         "explanation": "Uygulama çökmesi tespit edildi.",
         "step": "Crashlytics/Sentry üzerinden ilgili crash stack trace'ini bulun ve düzeltin."},
        {"title": "Bellek Kullanımını Kontrol Et", "who": "Mobile Dev", "priority": "high",
         "explanation": "OOM (Out of Memory) crash olabilir.",
         "step": "Çağrı sırasındaki bellek kullanım grafiklerini inceleyin."},
        {"title": "WebRTC Library Versiyonunu Kontrol Et", "who": "Mobile Dev", "priority": "medium",
         "explanation": "Bilinen bir WebRTC bug'ı olabilir.",
         "step": "Kullanılan Jitsi/WebRTC versiyonunun bilinen sorunlarını kontrol edin."},
    ],
    "GSM_CONFLICT": [
        {"title": "GSM Çağrı Çakışmasını Doğrula", "who": "Mobile Dev", "priority": "high",
         "explanation": "Gelen GSM çağrısı VoIP çağrısını kesintiye uğratmış.",
         "step": "GSM çağrı zamanlamasını ve VoIP oturumunun ne zaman kesildiğini karşılaştırın."},
        {"title": "Audio Focus Yönetimini İncele", "who": "Mobile Dev", "priority": "medium",
         "explanation": "Audio focus kaybı VoIP çağrısını durdurmuş olabilir.",
         "step": "AudioManager focus change event'lerini inceleyin."},
    ],
    "CALL_SUCCESS": [
        {"title": "Sorun Yok — Çağrı Başarılı", "who": "Support", "priority": "low",
         "explanation": "Bu çağrı başarıyla tamamlanmış. Herhangi bir müdahale gerekmiyor.",
         "step": "Kullanıcıya çağrının başarılı olduğunu bildirin."},
    ],
    "UNKNOWN_FAILURE": [
        {"title": "Ek Log Toplama", "who": "Support", "priority": "high",
         "explanation": "Kök neden belirlenemedi. Daha fazla log verisi gerekli.",
         "step": "Kullanıcıdan verbose logging aktif edilerek tekrar deneme yapmasını isteyin."},
        {"title": "Manuel İnceleme Gerekli", "who": "Mobile Dev", "priority": "medium",
         "explanation": "Otomatik analiz sonuçsuz kaldı.",
         "step": "Raw log dosyasını manuel olarak inceleyin ve yeni pattern ekleyin."},
    ],
    "DTLS_FAILURE": [
        {"title": "DTLS Handshake Başarısızlığını İncele", "who": "Mobile Dev", "priority": "high",
         "explanation": "Medya şifreleme bağlantısı kurulamadı.",
         "step": "DTLS sertifika exchange loglarını ve timeout durumlarını inceleyin."},
    ],
    "CALL_MISSED": [
        {"title": "Neden Cevaplanmadığını Araştır", "who": "Support", "priority": "medium",
         "explanation": "Çağrı cevapsız kaldı. PN durumu ve bildirim görünürlüğü kontrol edilmeli.",
         "step": "PN alınıp alınmadığını, bildirimin gösterilip gösterilmediğini doğrulayın."},
    ],
}


def generate_action_plan(
    classification: str,
    state: CanonicalAnalysisState | None = None,
    evidence_count: int = 0,
) -> list[ActionItem]:
    """Generate recommended action items for a given classification."""
    templates = _ACTION_TEMPLATES.get(classification, _ACTION_TEMPLATES["UNKNOWN_FAILURE"])

    items: list[ActionItem] = []
    for t in templates:
        items.append(ActionItem(
            action_title=t["title"],
            who_should_check=t["who"],
            priority=t["priority"],
            explanation=t["explanation"],
            concrete_next_step=t["step"],
        ))

    return items

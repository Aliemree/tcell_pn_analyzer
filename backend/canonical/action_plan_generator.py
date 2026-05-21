"""
Action Plan Generator — produces recommended actions based on classification.

Each classification maps to a set of template-based action items with
responsible team assignments and priority levels.
"""

from __future__ import annotations

from models.schemas import ActionItem, CanonicalAnalysisState


_ACTION_TEMPLATES: dict[str, list[dict]] = {
    "PN_FAILURE": [
        {"title": "Check FCM/APNs Token Validity", "who": "Backend Dev", "priority": "critical",
         "explanation": "The push notification did not reach the device. The token may be expired or invalid.",
         "step": "Check the device token and latest delivery status in the backend push service."},
        {"title": "Inspect Device Connectivity", "who": "Mobile Dev", "priority": "high",
         "explanation": "PN cannot be received if the device has no network connectivity.",
         "step": "Check the user's Wi-Fi/LTE state and battery saver mode at the time of the call."},
        {"title": "Check PN Service Health", "who": "Backend Dev", "priority": "high",
         "explanation": "There may be a connectivity issue with FCM/APNs.",
         "step": "Review delivery rate and error rate in the push service dashboards."},
        {"title": "Inspect App Background Restrictions", "who": "Mobile Dev", "priority": "medium",
         "explanation": "Android battery optimization may block PN delivery.",
         "step": "Check app battery settings and Doze mode allowlisting on the device."},
    ],
    "RACE_CONDITION": [
        {"title": "Inspect Token Synchronization Timing", "who": "Mobile Dev", "priority": "critical",
         "explanation": "The token was not ready when PN arrived. This indicates a synchronization issue.",
         "step": "Review token-check timing and fallback behavior in VoipPnFetcher."},
        {"title": "Measure Token Refresh Duration", "who": "Mobile Dev", "priority": "high",
         "explanation": "Token refresh may be too slow.",
         "step": "If token refresh exceeds 5 seconds, update the timeout/retry strategy."},
        {"title": "Validate Fallback Mechanism", "who": "Mobile Dev", "priority": "medium",
         "explanation": "An alternate flow should activate when the token is missing.",
         "step": "Verify that initiate fallback over XMPP works when token is null."},
    ],
    "TOKEN_DELAY": [
        {"title": "Measure and Reduce Token Delay", "who": "Mobile Dev", "priority": "high",
         "explanation": "The token arrived late, preventing call setup during that interval.",
         "step": "Extract token-ready duration from logs; delays above 3 seconds are unacceptable."},
        {"title": "Add Preemptive Token Fetch", "who": "Mobile Dev", "priority": "medium",
         "explanation": "The token should be ready proactively before PN arrives.",
         "step": "Add a mechanism that periodically refreshes the token while the app is foregrounded."},
    ],
    "XMPP_FAILURE": [
        {"title": "Check XMPP Server Reachability", "who": "Backend Dev", "priority": "critical",
         "explanation": "XMPP connection could not be established. The server may be unreachable.",
         "step": "Check XMPP server logs and uptime metrics."},
        {"title": "Inspect DNS Resolution", "who": "Network Team", "priority": "high",
         "explanation": "DNS issues may block the XMPP connection.",
         "step": "Test XMPP server DNS lookup from the device."},
        {"title": "Check TLS/SSL Certificate Validity", "who": "Backend Dev", "priority": "medium",
         "explanation": "The certificate may have expired.",
         "step": "Check the XMPP server SSL certificate expiration date."},
        {"title": "Inspect Device Network Restrictions", "who": "Mobile Dev", "priority": "medium",
         "explanation": "A firewall or proxy may be blocking the XMPP port.",
         "step": "Test port 5222/5223 reachability from different networks."},
    ],
    "ICE_FAILURE": [
        {"title": "Check TURN/STUN Server Reachability", "who": "Backend Dev", "priority": "critical",
         "explanation": "ICE connection could not be established. TURN/STUN servers may be unreachable.",
         "step": "Inspect TURN server logs for authentication and relay allocation errors."},
        {"title": "Inspect NAT Traversal", "who": "Network Team", "priority": "high",
         "explanation": "ICE may fail behind symmetric NAT.",
         "step": "Determine the device NAT type and evaluate whether TURN relay must be forced."},
        {"title": "Inspect ICE Candidate Gathering", "who": "Mobile Dev", "priority": "medium",
         "explanation": "ICE candidates may not have been gathered or exchanged.",
         "step": "Check ICE gathering duration and candidate exchange completion."},
        {"title": "Review Firewall Rules", "who": "Network Team", "priority": "medium",
         "explanation": "UDP ports may be blocked.",
         "step": "Verify that UDP 3478 and the 49152-65535 port range are open."},
    ],
    "MEDIA_FAILURE": [
        {"title": "Check Codec Compatibility", "who": "Mobile Dev", "priority": "high",
         "explanation": "ICE succeeded but media flow was not established. Codec incompatibility may be present.",
         "step": "Compare codec lists in the SDP offer/answer."},
        {"title": "Inspect SRTP/DTLS Handshake", "who": "Mobile Dev", "priority": "high",
         "explanation": "Media encryption handshake may have failed.",
         "step": "Check DTLS handshake logs and certificate exchange state."},
        {"title": "Evaluate Bandwidth", "who": "Network Team", "priority": "medium",
         "explanation": "Insufficient bandwidth may block media setup.",
         "step": "Inspect network speed and packet loss at the time of the call."},
    ],
    "NETWORK_FAILURE": [
        {"title": "Inspect Network Transition", "who": "Network Team", "priority": "high",
         "explanation": "The network connection may have dropped or changed.",
         "step": "Check for Wi-Fi/LTE transitions, signal loss, or DNS failures."},
        {"title": "Inspect Socket Connection Errors", "who": "Mobile Dev", "priority": "high",
         "explanation": "TCP/UDP socket connection may have failed.",
         "step": "Review socket error logs and reconnection attempts."},
    ],
    "CLIENT_CRASH": [
        {"title": "Inspect Crash Logs", "who": "Mobile Dev", "priority": "critical",
         "explanation": "An app crash was detected.",
         "step": "Find and fix the related crash stack trace in Crashlytics/Sentry."},
        {"title": "Check Memory Usage", "who": "Mobile Dev", "priority": "high",
         "explanation": "This may be an OOM (Out of Memory) crash.",
         "step": "Inspect memory usage graphs during the call."},
        {"title": "Check WebRTC Library Version", "who": "Mobile Dev", "priority": "medium",
         "explanation": "A known WebRTC bug may be involved.",
         "step": "Check known issues for the Jitsi/WebRTC version in use."},
    ],
    "GSM_CONFLICT": [
        {"title": "Verify GSM Call Conflict", "who": "Mobile Dev", "priority": "high",
         "explanation": "An incoming GSM call interrupted the VoIP call.",
         "step": "Compare GSM call timing with the point where the VoIP session was interrupted."},
        {"title": "Inspect Audio Focus Handling", "who": "Mobile Dev", "priority": "medium",
         "explanation": "Audio focus loss may have stopped the VoIP call.",
         "step": "Inspect AudioManager focus change events."},
    ],
    "CALL_SUCCESS": [
        {"title": "No Issue - Call Successful", "who": "Support", "priority": "low",
         "explanation": "This call completed successfully. No action is required.",
         "step": "Inform the user that the call completed successfully."},
    ],
    "UNKNOWN_FAILURE": [
        {"title": "Collect Additional Logs", "who": "Support", "priority": "high",
         "explanation": "Root cause could not be determined. More log data is required.",
         "step": "Ask the user to retry with verbose logging enabled."},
        {"title": "Manual Review Required", "who": "Mobile Dev", "priority": "medium",
         "explanation": "Automatic analysis was inconclusive.",
         "step": "Manually inspect the raw log file and add new patterns if needed."},
    ],
    "DTLS_FAILURE": [
        {"title": "Inspect DTLS Handshake Failure", "who": "Mobile Dev", "priority": "high",
         "explanation": "Media encryption connection could not be established.",
         "step": "Inspect DTLS certificate exchange logs and timeout states."},
    ],
    "CALL_MISSED": [
        {"title": "Investigate Why the Call Was Not Answered", "who": "Support", "priority": "medium",
         "explanation": "The call was missed. PN state and notification visibility should be checked.",
         "step": "Verify whether PN was received and whether the notification was displayed."},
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

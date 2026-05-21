# NP_AI - VoIP Log Analysis System

NP_AI is a deterministic troubleshooting platform for Turkcell BiP mobile logs. It analyzes Android and iOS application logs to diagnose Push Notification, XMPP signaling, and WebRTC media issues in VoIP call flows.

## What It Does

The analyzer answers questions such as:

| Question | Detected Evidence |
|---|---|
| Did the push notification arrive? | `PN_RECEIVED` / `PN_FAILURE` |
| Did the app wake up? | `APP_WAKE` / `APP_LAUNCH` |
| Was the token ready? | `TOKEN_READY` / `TOKEN_MISSING` / `TOKEN_DELAY` |
| Was XMPP connected? | `XMPP_CONNECTED` / `XMPP_ERROR` / `XMPP_TIMEOUT` |
| Was the call answered and joined? | `CALL_ANSWERED` / `CONFERENCE_JOINED` |
| Did ICE succeed? | `ICE_CONNECTED` / `ICE_FAILED` / `ICE_TIMEOUT` |
| Did media flow? | `MEDIA_ESTABLISHED` / `P2P_ESTABLISHED` |
| Was there a client crash? | `JS_CRASH` / `JINGLE_TIMEOUT` |
| Why did the call end? | `CALL_TERMINATED` + reason |
| Who called whom? | Client A / Client B MSISDN and direction |

The output is evidence-based. It does not guess; it explains the root cause from log signals.

## Features

- TxnID-focused analysis with a context window around the selected transaction.
- Three-step frontend flow: upload, configure, results.
- Automatic TxnID, Call ID, Room Name, platform, and session detection.
- Client A/B MSISDN detection and call direction inference.
- Android and iOS event extraction for PN, token, XMPP, ICE, media, crash, and termination states.
- Secondary issue reporting in addition to the primary classification.
- Timeline generation with prioritized evidence.
- English root cause, summary, report, action plan, and UI text.
- PostgreSQL-backed analysis history via Docker Compose.
- Next.js frontend and FastAPI backend.

## Project Structure

```text
NP_AI/
├── backend/
│   ├── main.py
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── canonical/
│   ├── event_engine/
│   ├── models/
│   ├── parser/
│   ├── report/
│   ├── rule_engine/
│   ├── sessionizer/
│   ├── storage/
│   │   └── db.py
│   ├── timeline/
│   ├── txn_analyzer/
│   └── utils/
├── frontend/
│   ├── Dockerfile
│   ├── next.config.js
│   ├── package.json
│   └── src/
├── docker-compose.yml
└── README.md
```

## Run With Docker

Requirements:

| Tool | Version |
|---|---|
| Docker | 24+ |
| Docker Compose | 2.20+ |

Start the stack:

```bash
docker compose up -d --build
```

Services:

- `postgres`: PostgreSQL 16 on port `5432`
- `backend`: FastAPI on port `8000`
- `frontend`: Next.js on port `3000`

Open the app at:

```text
http://localhost:3000
```

Stop the stack:

```bash
docker compose down
```

Reset persisted analysis history:

```bash
docker compose down -v
```

## API Endpoints

| Endpoint | Description |
|---|---|
| `GET /health` | Backend health check |
| `POST /api/preview-upload` | Preview uploaded files and detect IDs before full analysis |
| `POST /api/analyze-case` | Main combined analysis endpoint |
| `POST /api/analyze` | Analyze all detected sessions in a file |
| `POST /api/analyze-txn` | Legacy TxnID analysis endpoint |
| `POST /api/scan-critical` | Scan for critical cases |
| `POST /api/scan-all` | Scan every detected session and return aggregate stats |
| `GET /api/history` | Analysis history |
| `GET /api/history/{id}` | Analysis detail |
| `GET /api/history-filtered` | Filtered analysis history |
| `DELETE /api/history/{id}` | Delete one history entry |
| `GET /api/report/{id}/executive` | Executive Markdown report |
| `GET /api/report/{id}/technical` | Technical Markdown report |
| `GET /api/report/{id}/full` | Full JSON result |
| `POST /api/export` | Export results |

## Analysis Flow

1. Find log lines containing the selected TxnID.
2. Extract Call ID, Room Name, JID, platform, and related identifiers.
3. Build a focused context window.
4. Extract VoIP events with deterministic pattern matching.
5. Group events into call sessions.
6. Infer PN, token, XMPP, ICE, media, crash, network, and termination states.
7. Classify the root cause.
8. Generate summary, timeline, evidence, and recommended actions.
9. Persist the result in PostgreSQL.

## Classification Examples

| Classification | Meaning |
|---|---|
| `CALL_SUCCESS` | The call completed successfully |
| `NORMAL_USER_TERMINATION` | The call ended normally |
| `CLIENT_CRASH` | A JS/Hermes crash terminated the WebRTC stack |
| `MEDIA_FAILURE` | Media could not be established or did not flow |
| `PN_FAILURE` | Push notification did not reach the device |
| `TOKEN_DELAY` | Token was not ready when PN arrived, then became ready later |
| `RACE_CONDITION` | PN arrived but token never became ready |
| `NETWORK_FAILURE` | Network connection failed or dropped |
| `XMPP_FAILURE` | XMPP signaling failed or timed out |
| `ICE_FAILURE` | Peer-to-peer media path could not be established |
| `GSM_CONFLICT` | A GSM call conflicted with the VoIP call |
| `DTLS_FAILURE` | DTLS handshake failed |
| `TIMEOUT_FAILURE` | Setup started but did not complete in time |
| `CALL_MISSED` | The call rang but was not answered |
| `CALL_UNREACHABLE` | The target device was unreachable |

## Troubleshooting

| Problem | Check |
|---|---|
| Backend does not start | `docker compose logs backend` |
| PostgreSQL connection fails | `docker compose logs postgres` and `docker compose ps` |
| Frontend cannot reach the API | Confirm `frontend`, `backend`, and `postgres` are all `Up` |
| Ports 8000 or 3000 are busy | Stop the conflicting process or run `docker compose down` |
| History disappeared | The `postgres_data` volume may have been removed with `docker compose down -v` |

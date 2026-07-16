# PN_AI — VoIP Log Analysis Platform

PN_AI is a deterministic platform for extracting evidence from Android and iOS VoIP logs and classifying likely failure causes.

> [!IMPORTANT]
> PN_AI is an independent engineering project developed during the Turkcell USİD internship program around a real VoIP log analysis problem. It is not an official Turkcell product. No company logs, credentials or customer data are included in this repository.

## Screenshots

Verified application screenshots are not currently stored in the repository. See [`docs/screenshots/README.md`](docs/screenshots/README.md) for the capture checklist. No placeholder or third-party image is used here.

## Problem

VoIP troubleshooting often requires correlating events spread across large mobile logs. Push Notification delivery, token readiness, XMPP signaling, ICE negotiation and media state can fail independently, while the useful evidence remains mixed with unrelated application activity.

## Solution

PN_AI narrows analysis to a transaction or time range, normalizes Android and iOS events, groups related events into sessions and evaluates the resulting state with deterministic rules. The output includes a root-cause classification, supporting evidence, a relative timeline and recommended checks.

## Key Features

- Android and iOS log parsing with automatic platform detection
- TxnID, Call ID, room and session correlation
- Push Notification, token, XMPP, ICE, media, crash and termination event extraction
- Deterministic state construction and root-cause classification
- Consistency checks, confidence breakdown and secondary issue reporting
- Evidence lists, relative timelines and technical or executive reports
- PostgreSQL-backed analysis history
- ZIP preview and safe extraction checks
- PII masking utilities for identifiers found in logs

## System Architecture

```mermaid
flowchart LR
    A[Log or ZIP upload] --> B[Preview and platform detection]
    B --> C[Parser and identifier extraction]
    C --> D[Event extraction]
    D --> E[Sessionization and TxnID analysis]
    E --> F[Canonical state builder]
    F --> G[Deterministic rule engine]
    G --> H[Root cause, evidence and timeline]
    H --> I[(PostgreSQL history)]
    H --> J[Next.js results UI]
```

## Analysis Flow

1. Preview the uploaded files and detect supported log content.
2. Select a TxnID or time range and extract related identifiers.
3. Normalize relevant Push Notification, token, XMPP, ICE and media events.
4. Group events into call sessions and build a canonical state.
5. Apply deterministic classification and consistency rules.
6. Return the root cause, evidence, timeline and follow-up actions.
7. Store the analysis result in PostgreSQL when persistence is available.

## Technology Stack

| Layer | Technologies |
|---|---|
| Backend | Python, FastAPI, Pydantic |
| Analysis | Deterministic parsers, sessionization and rule engine |
| Frontend | Next.js 14, React, TypeScript, Tailwind CSS |
| Database | PostgreSQL 16 |
| Runtime | Docker, Docker Compose |

## Project Structure

```text
tcell_pn_analyzer/
├── backend/
│   ├── canonical/       # State construction, consistency and confidence
│   ├── event_engine/    # Deterministic event extraction
│   ├── parser/          # Android, iOS and shared log parsing
│   ├── report/          # Evidence and report generation
│   ├── rule_engine/     # Root-cause classification rules
│   ├── sessionizer/     # Call-session grouping
│   ├── storage/         # PostgreSQL persistence
│   ├── timeline/        # Relative event timeline
│   ├── txn_analyzer/    # Transaction-focused analysis
│   └── main.py          # FastAPI application
├── frontend/            # Next.js application
├── docs/screenshots/    # Screenshot capture guidance
├── .env.example
└── docker-compose.yml
```

## Configuration

Docker Compose requires a PostgreSQL password and reads it from a local `.env` file:

```bash
cp .env.example .env
```

Set `POSTGRES_PASSWORD` in `.env` before starting the stack. Do not commit `.env`.

| Variable | Purpose |
|---|---|
| `POSTGRES_DB` | Local PostgreSQL database name |
| `POSTGRES_USER` | Local PostgreSQL user |
| `POSTGRES_PASSWORD` | Required local PostgreSQL password |
| `POSTGRES_PORT` | PostgreSQL host port; defaults to `5432` |
| `BACKEND_PORT` | FastAPI host port; defaults to `8000` |
| `FRONTEND_PORT` | Next.js host port; defaults to `3000` |

## Run With Docker Compose

Requirements: Docker Engine 24+ and Docker Compose 2.20+.

```bash
docker compose up --build
```

Open the frontend at `http://localhost:3000`. The FastAPI documentation is available at `http://localhost:8000/docs`.

The browser calls same-origin `/api/*` paths. Next.js proxies those requests to the backend service over the internal Compose network, so the Docker-only `backend` hostname is never exposed to browser code.

Stop the stack:

```bash
docker compose down
```

Remove the local analysis database as well:

```bash
docker compose down -v
```

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | Service health |
| `POST` | `/api/preview-upload` | Inspect files and detect identifiers before analysis |
| `POST` | `/api/analyze` | Analyze detected sessions in an uploaded file |
| `POST` | `/api/analyze-text` | Analyze submitted log text |
| `POST` | `/api/analyze-txn` | Run TxnID-focused analysis |
| `POST` | `/api/analyze-case` | Run the combined TxnID or time-range workflow |
| `POST` | `/api/scan-critical` | Find sessions with critical classifications |
| `POST` | `/api/scan-all` | Analyze all detected sessions and aggregate results |
| `GET` | `/api/dashboard` | Return dashboard aggregates |
| `GET` | `/api/history` | List recent analysis history |
| `GET` | `/api/history/{row_id}` | Return one stored result |
| `GET` | `/api/history-filtered` | Filter stored analysis history |
| `DELETE` | `/api/history/{history_id}` | Delete one stored result |
| `GET` | `/api/report/{analysis_id}/executive` | Generate an executive Markdown report |
| `GET` | `/api/report/{analysis_id}/technical` | Generate a technical Markdown report |
| `GET` | `/api/report/{analysis_id}/full` | Return the full stored JSON result |
| `POST` | `/api/export` | Export analysis output |

## Synthetic Example Result

The following example is entirely artificial and does not represent a real subscriber, device or company log:

```json
{
  "txn_id": "synthetic-txn-001",
  "platform": "android",
  "classification": "ICE_FAILURE",
  "root_cause": "ICE negotiation did not reach a connected state in the selected session.",
  "canonical_state": {
    "pn_state": "RECEIVED",
    "token_state": "READY",
    "xmpp_state": "CONNECTED",
    "ice_state": "FAILED",
    "media_state": "NOT_ESTABLISHED"
  },
  "evidence": [
    "00:00.000 — synthetic PN_RECEIVED event",
    "00:00.240 — synthetic TOKEN_READY event",
    "00:02.100 — synthetic ICE_FAILED event"
  ]
}
```

## Privacy

- Do not commit production logs, exported reports, phone numbers, tokens or user identifiers.
- `.gitignore` excludes common log, text, archive, database and local environment files.
- Use synthetic fixtures for documentation and testing.
- Review every screenshot for identifiers and company information before publishing it.

## Testing and Limitations

The repository does not currently include an automated backend test suite. Validation therefore focuses on Python compilation, application import, frontend production build and Docker Compose configuration.

Classification is deterministic and depends on the event patterns present in the selected log context. Missing, reordered or previously unseen log formats can produce incomplete states. The platform supports troubleshooting workflows; it does not replace production observability, security review or operator judgment.

## License

No license file is currently included. All rights remain with the repository owner unless a license is added later.

# RUSHD AI
## Government Procurement Intelligence Assistant

**From Procurement Data to Smarter Decisions.**

RUSHD AI is a procurement intelligence application that transforms government procurement records into accessible analytics and natural-language insights. It combines a React dashboard, a Python FastAPI backend, MongoDB analytics, LangGraph-based planning, and a local Ollama language model.

> This README describes the inspected local development setup. It is not a production deployment or security guide.

## 1. Features

- Procurement dashboard with spending and purchasing analytics.
- Natural-language questions about procurement data.
- Arabic and English user interfaces, including RTL and LTR layouts.
- Date-range filtering for procurement analytics.
- Quarterly spending analysis.
- Top procurement categories and line-item analysis.
- Contextual follow-up questions and dashboard-selected context.
- Local AI planning through Ollama, with a rules-based fallback.
- Responsive desktop and laptop layout validation.

## 2. Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI, Uvicorn |
| Database | MongoDB, PyMongo |
| AI orchestration | LangGraph |
| Local model runtime | Ollama |
| Local model | `qwen2.5-coder:1.5b` |
| AI client | OpenAI-compatible Python SDK |
| Frontend | React, Vite |
| Backend tests | pytest |
| UI tests | Playwright |
| Frontend linting | Oxlint |

The OpenAI Python SDK is used to communicate with Ollama's OpenAI-compatible local API. A real OpenAI cloud API key is not required for the local planner.

## 3. Project Structure

```text
procurement-ai-assistant/
├── backend/
│   ├── api/
│   │   ├── main.py
│   │   ├── planner.py
│   │   └── conversation_memory.py
│   ├── backend/
│   │   ├── data_access.py
│   │   ├── procurement_query_service.py
│   │   └── backend/             # database and analytics modules
│   ├── data_cleaning.py
│   ├── data_transformation.py
│   ├── ingestion_config.py
│   └── mongodb_ingestion.py
├── data/
│   └── PURCHASE ORDER DATA EXTRACT 2012-2015_0.csv
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── DateRangePicker.jsx
│   │   ├── App.css
│   │   └── index.css
│   ├── package.json
│   └── package-lock.json
├── tests/
│   ├── test_api.py
│   ├── test_contextual_answer_routing.py
│   ├── test_conversation_memory.py
│   ├── test_planner.py
│   └── test_top_line_items.py
├── tools/
│   └── responsive-audit/
│       ├── playwright.config.cjs
│       ├── profiles.json
│       ├── profile-manifest.json
│       └── tests/
├── requirements.txt
├── .gitignore
└── README.md
```

## 4. Dataset and Procurement Identity

The inspected local CSV is:

`data/PURCHASE ORDER DATA EXTRACT 2012-2015_0.csv`

Its observed file size is approximately 155.9 MiB. The validated dataset contains 346,018 procurement line-item records.

Procurement-order analytics use this operational composite identity:

1. `Purchase Order Number`
2. `Supplier Code`
3. `Department Name`

The validated distinct composite identity count is 204,157. This is a candidate operational key derived from the available fields; it is not asserted to be an official source-system identifier. Missing supplier-code values are retained as a shared missing-value component during identity counting.

### Date and Amount Fields

- Time-based analytics use `Creation_Date_BSON`.
- Recorded spending uses `Total_Price_Cleaned_BSON`.
- `Purchase_Date_BSON` has known data-quality anomalies and is not the selected analytics date field.
- Date filters include the start date and the entire end date. A reversed date range is rejected.
- Top line items are ranked by line-item record count, not physical purchase quantity.

## 5. Architecture and Question Processing

```text
Browser
   │
   ▼
React Frontend
   │ HTTP API
   ▼
FastAPI Backend
   │
   ▼
LangGraph Question Planner
   ├── Ollama local model
   └── Rules-based planner / fallback
   │
   ▼
Validated intent and parameters
   │
   ▼
Read-only MongoDB analytics
   │
   ▼
Structured result and answer
   │
   ▼
React Frontend
```

The planner classifies questions and may extract dates or a category name. The backend validates the resulting plan against the supported intents and permitted fields before running the associated analytics. The model does not generate and execute arbitrary MongoDB commands. Deterministic question types may be handled by rules; Ollama connection or response failures fall back to rules-based planning.

### Supported Question Types

| Intent | Purpose |
|---|---|
| `overview` | Overall procurement record count, distinct procurement identity count, and recorded spending |
| `orders_by_date` | Distinct procurement identities and line-item records within a date range |
| `highest_spending_quarter` | Quarter with the highest recorded spending |
| `top_categories` | Procurement categories ranked by line-item count |
| `top_line_items` | Line items ranked by record count |
| `category_details` | Metrics for a specified category |

The `/api/ask` response includes the question, intent, planner source (`ollama` or `rules`), answer, structured data, conversation ID, turn count, and retained messages.

## 6. API Endpoints

The FastAPI application exposes these primary application endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Application information |
| GET | `/health` | Database connectivity and record count |
| GET | `/api/overview` | Overall procurement metrics |
| GET | `/api/analytics/orders` | Date-based procurement analytics |
| GET | `/api/analytics/spending-by-quarter` | Quarterly spending analytics |
| GET | `/api/analytics/top-categories` | Top procurement categories |
| GET | `/api/analytics/top-line-items` | Top procurement line items |
| POST | `/api/ask` | Natural-language question processing |
| GET | `/api/conversations/{conversation_id}` | Retained conversation messages |

FastAPI also provides its standard API documentation routes. When the backend is running, interactive API documentation is available at `http://127.0.0.1:8000/docs`.

Analytics endpoints accept optional `start_date` and `end_date` parameters in `YYYY-MM-DD` format. Category and line-item endpoints accept `limit` from 1 through 50 (default 10).

## 7. Inspected Local Environment

The following versions were observed in the local development environment during validation on November 17, 2026. They describe that environment and are not necessarily minimum supported versions.

| Component | Observed version / value |
|---|---|
| Python | 3.12.10 |
| Node.js | 26.13.1 |
| npm | 11.20.0 |
| MongoDB Server | 8.0.34 |
| Ollama | 0.40.16 |
| Ollama model | `qwen2.5-coder:1.5b` (about 986 MB) |

### Required Local Services

- MongoDB listening at `localhost:27017`.
- Ollama API available at `http://127.0.0.1:11434`.
- The `qwen2.5-coder:1.5b` model available in Ollama.
- Google Chrome available for the configured Playwright UI tests.

### MongoDB Configuration

The inspected configuration is in `backend/ingestion_config.py`:

| Setting | Value |
|---|---|
| URI | `mongodb://localhost:27017` |
| Database | `procurement_ai` |
| Procurement collection | `procurements` |
| Ingestion progress collection | `ingestion_progress` |
| Expected source records | 346,018 |

**The application expects the MongoDB database to be populated already.** Starting the API does not automatically import the CSV.

## 8. Installation and Configuration

These are setup instructions; they do not imply that any package or model has been installed by reading this document. Review package and model download sizes and requirements before running installation or download commands.

### Python Environment

From the project root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The backend dependencies are pinned in `requirements.txt`.

### Frontend Dependencies

From the `frontend` directory:

```powershell
npm.cmd ci
```

`package-lock.json` is provided to reproduce the frontend dependency tree.

### Ollama Model

The planner defaults to the following local configuration:

| Environment variable | Default |
|---|---|
| `OLLAMA_BASE_URL` | `http://127.0.0.1:11434/v1` |
| `OLLAMA_MODEL` | `qwen2.5-coder:1.5b` |
| `OLLAMA_TIMEOUT_SECONDS` | `90` |

Optional PowerShell overrides (in the terminal used to start the backend):

```powershell
$env:OLLAMA_BASE_URL = "http://127.0.0.1:11434/v1"
$env:OLLAMA_MODEL = "qwen2.5-coder:1.5b"
$env:OLLAMA_TIMEOUT_SECONDS = "90"
```

No real `OPENAI_API_KEY` is required for the local Ollama planner. If the model is not already present, obtaining it requires a separate Ollama model download; check its size and local hardware requirements before doing so.

## 9. Run the Application

Ensure MongoDB is running and the Ollama API and required model are available before starting the application.

### Start the Backend

From the project root, in PowerShell:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.api.main:app --host 127.0.0.1 --port 8000
```

Backend base URL: `http://127.0.0.1:8000`

API documentation: `http://127.0.0.1:8000/docs`

### Start the Frontend

Open a separate PowerShell terminal:

```powershell
Set-Location "D:\AI-Projects\procurement-ai-assistant\frontend"
$env:VITE_API_BASE_URL = "http://127.0.0.1:8000"
npm.cmd run dev -- --host 127.0.0.1
```

Frontend URL: `http://127.0.0.1:5173`

The frontend uses `VITE_API_BASE_URL` when provided and otherwise defaults to `http://127.0.0.1:8000`. Run the backend and frontend in separate terminals. The backend CORS configuration includes the local Vite development origins inspected in `backend/api/main.py`.

## 10. Conversational Memory and Browser Storage

Backend conversation state is held temporarily in process memory (RAM), not persisted in MongoDB.

| Setting | Current implementation |
|---|---|
| Session time-to-live | 30 minutes |
| Maximum active sessions | 500 |
| Maximum retained messages per session | 20 |

The frontend stores the conversation ID and displayed conversation messages in browser `sessionStorage` for the current tab. A page reload in that tab can restore the ID and displayed messages while the backend session still exists. Closing the tab ends that browser session. Restarting the backend clears its in-memory conversation sessions; browser-cached display messages do not restore the lost server-side context.

The language selection currently defaults to English on page load and is not persisted across reloads.

## 11. Testing and Quality Checks

### Backend Tests

Run from the project root:

```powershell
.\.venv\Scripts\python.exe -m pytest tests -q
```

The backend tests cover API endpoints, analytics, composite identity counting, date validation, planner classification and fallback, conversation memory, contextual routing, and top line-item analytics.

### Frontend Build and Lint

Run from the `frontend` directory:

```powershell
npm.cmd run build
npm.cmd run lint
```

### Playwright UI and Responsive Tests

The Playwright configuration does **not** start the backend or frontend servers automatically. Start both services first. The tests use the local Vite URL, Chromium via the installed Chrome channel, one worker, and no automatic retries.

From the `frontend` directory, run:

```powershell
.\node_modules\.bin\playwright.cmd test --config ..\tools\responsive-audit\playwright.config.cjs
```

The configured HTML, JSON, and test artifacts are written below `tools/responsive-audit/artifacts/`.

### Responsive Audit Scope

- 200 unique desktop and laptop viewport profiles.
- Two application directions: RTL and LTR.
- 400 expected viewport audits.
- Checks include horizontal page overflow, visible elements escaping the viewport, overlaps among selected layout siblings, and the quarterly chart's internal scrolling state.

The automated audit does not determine visual aesthetics, semantic correctness of all content, or whether every text truncation is acceptable. Those require additional review.

## 12. Latest Recorded Validation

The following validation results reflect the latest confirmed project test runs available for handover in November 2026:

| Check | Recorded result |
|---|---|
| Backend test suite | 100 passed |
| Frontend production build | Passed |
| Frontend lint | 0 warnings, 0 errors |
| Playwright UI suite | 18 passed |
| Responsive viewport checks | 400/400 passed |

The backend test run reported two non-blocking dependency deprecation warnings (Starlette/AnyIO and LangGraph/LangChain). These are historical validation results, not a guarantee that future changes or other environments will produce identical outcomes.

## 13. Data Safety and Operational Notes

- The analytics API is intended for read-only procurement analysis.
- MongoDB must already contain the expected procurement data before using the dashboard.
- `backend/mongodb_ingestion.py` contains database write operations. It is not part of normal API startup; do not run ingestion simply to launch the application.
- The data cleaning and transformation modules participate in the ingestion preparation flow. Do not run ingestion or transformation scripts against the local data without a clear operational reason and an approved backup/recovery plan.
- The root `.gitignore` excludes local data, environment files, and project backups. Verify repository contents before publishing.
- The source dataset's redistribution and licensing terms must be checked before sharing the CSV.
- This README describes the inspected local development setup. Production deployment would require separate review of authentication, authorization, network exposure, secrets management, persistence, monitoring, and operational recovery.

---

**RUSHD AI — Government Procurement Intelligence Assistant**<br>
*From Procurement Data to Smarter Decisions.*

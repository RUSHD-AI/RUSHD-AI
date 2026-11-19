# RUSHD AI
# Operations Guide — British English

**Document purpose:** Local operation, verification, backup and recovery reference.
**Project:** RUSHD AI — Government Procurement Intelligence Assistant.
**Guide language:** British English.
**Environment reference date:** 19 November 2026.

## 1. Purpose of this guide

This guide describes how to operate the RUSHD AI application in its verified local Windows environment. It covers the application components, prerequisites, service start-up and shutdown, basic readiness checks, and MongoDB backup and test-restoration procedures.

The guide is an operational reference for the existing project. It does not constitute approval to deploy the application to a public production environment.

## 2. Technical components

- **Backend:** Python application using FastAPI for the HTTP API.
- **AI orchestration:** LangGraph-based planning, with rules-based fallback behaviour.
- **Local language model service:** Ollama, with the `qwen2.5-coder:1.5b` model available in the verified environment.
- **Frontend:** React application served and built using Vite.
- **Database:** MongoDB, storing the procurement records and ingestion progress.
- **Quality assurance:** Python tests and browser-based Playwright tests, alongside responsive-layout checks.

The application provides an Arabic and English interface for analysing government procurement data. Time-based analytics use the creation-date field because anomalies were identified in some purchase-date values.

## 3. Project paths and database

| Item | Location or value |
|---|---|
| Project root | `D:\AI-Projects\procurement-ai-assistant` |
| Python virtual environment | `D:\AI-Projects\procurement-ai-assistant\.venv` |
| Backend application | `D:\AI-Projects\procurement-ai-assistant\backend` |
| Frontend application | `D:\AI-Projects\procurement-ai-assistant\frontend` |
| Documentation | `D:\AI-Projects\procurement-ai-assistant\docs` |
| Source CSV | `data\PURCHASE ORDER DATA EXTRACT 2012-2015_0.csv` |
| MongoDB database | `procurement_ai` |
| Main collection | `procurements` |
| Ingestion collection | `ingestion_progress` |
| Backup root | `D:\AI-Projects\procurement-ai-assistant-backups` |

The verified database contained 346,018 documents in `procurements` and 70 documents in `ingestion_progress`, giving 346,088 documents in total at the time of the recorded backup and restoration test.

The original CSV file and the production MongoDB database are source data. Do not overwrite, delete or replace them as part of routine application operation.

## 4. Operating requirements

The following versions were observed in the verified Windows environment on 19 November 2026. They record the tested environment and should not be interpreted as a general compatibility guarantee for other versions.

| Component | Observed version or requirement |
|---|---|
| Operating system | Windows |
| Python | 3.12.10 |
| Node.js | 26.13.1 |
| npm | 11.20.0 |
| MongoDB Server | 8.0.34 |
| Ollama | 0.40.16 |
| Available local model | `qwen2.5-coder:1.5b` |

The Python dependencies are installed in the project virtual environment. The frontend dependencies are managed through the project npm configuration. Do not reinstall, upgrade or replace dependencies without first reviewing the impact and obtaining approval.

## 5. Service addresses and ports

| Service | Local address | Port |
|---|---|---:|
| MongoDB | `127.0.0.1` | `27017` |
| Ollama API | `http://127.0.0.1:11434` | `11434` |
| FastAPI backend | `http://127.0.0.1:8000` | `8000` |
| Vite development frontend | `http://127.0.0.1:5173` | `5173` |
| Vite production preview | `http://127.0.0.1:4173` | `4173` |

The development frontend uses the backend at `http://127.0.0.1:8000` unless `VITE_API_BASE_URL` is explicitly set to another address.

## 6. Checking services before start-up

Before launching the application, check whether the required local services are listening. A port check confirms that a listener exists; it does not, on its own, prove that the application is functioning correctly.

```powershell
$Ports = 27017, 11434, 8000, 5173, 4173

foreach ($Port in $Ports) {
    $Listener = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    [PSCustomObject]@{
        Port = $Port
        Listening = [bool]$Listener
    }
}
```

When the backend is running, check its health endpoint:

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/health" -TimeoutSec 10 | Format-List
```

The expected healthy response reports `status: ok`, the `procurement_ai` database, the `procurements` collection, and 346,018 records in the verified environment.

When Ollama is required, check its local model list:

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 10
```

The verified environment has the `qwen2.5-coder:1.5b` model available. A model listed by this endpoint is installed; this check does not by itself confirm that a model is currently loaded.

## 7. Starting the backend

Open a dedicated PowerShell terminal for the backend. Run the following commands from the project root:

```powershell
Set-Location "D:\AI-Projects\procurement-ai-assistant"
.\.venv\Scripts\python.exe -m uvicorn backend.api.main:app --host 127.0.0.1 --port 8000
```

Keep this terminal open while the backend is in use. A successful start normally displays a Uvicorn message confirming that the server is running at `http://127.0.0.1:8000`.

Verify the backend using `http://127.0.0.1:8000/health` before relying on the frontend.

## 8. Starting the frontend

Open a separate PowerShell terminal for the frontend. Set the API base address and start the Vite development server:

```powershell
Set-Location "D:\AI-Projects\procurement-ai-assistant\frontend"
$env:VITE_API_BASE_URL = "http://127.0.0.1:8000"
npm.cmd run dev -- --host 127.0.0.1
```

Keep the terminal open while the development frontend is in use. Open `http://127.0.0.1:5173` in the browser.

The backend must be running and reachable for API-dependent features to work correctly.

## 9. Starting the production preview

The production preview serves the existing Vite build from the frontend `dist` directory. Check that the build is present before starting the preview:

```powershell
Set-Location "D:\AI-Projects\procurement-ai-assistant\frontend"
if (!(Test-Path ".\dist\index.html")) {
    throw "Production build not found. Review the build procedure before proceeding."
}
npm.cmd run preview -- --host 127.0.0.1 --port 4173 --strictPort
```

Open `http://127.0.0.1:4173` in the browser. The backend at port 8000 must also be available for API-dependent features.

The preview command does not create a new production build. Do not overwrite or regenerate the existing `dist` directory as part of routine start-up.

## 10. Safely stopping the application

Stop each application process from the PowerShell terminal in which it was started:

1. Select the backend terminal and press `Ctrl+C`.
2. Select the frontend development terminal and press `Ctrl+C`.
3. If the production preview is running, select its terminal and press `Ctrl+C` as well.

Only stop the application processes that you started. Do not use broad process-termination commands that might affect unrelated Python or Node.js applications.

The MongoDB Windows service and Ollama service are separate dependencies. Do not stop or disable them as part of the normal application shutdown procedure.

## 11. System readiness checks

After starting the required services, perform the following checks before using the application.

Check the backend health endpoint:

```powershell
$Health = Invoke-RestMethod -Uri "http://127.0.0.1:8000/health" -TimeoutSec 10
$Health | Format-List

if ($Health.status -ne "ok") {
    throw "Backend health check failed."
}
```

The verified environment returned a healthy status, database `procurement_ai`, collection `procurements`, and 346,018 records.

Check the frontend endpoints when the corresponding frontend process is running:

```powershell
$Urls = @(
    "http://127.0.0.1:5173",
    "http://127.0.0.1:4173"
)

foreach ($Url in $Urls) {
    try {
        $Response = Invoke-WebRequest -Uri $Url -TimeoutSec 10
        [PSCustomObject]@{ Url = $Url; StatusCode = $Response.StatusCode }
    }
    catch {
        [PSCustomObject]@{ Url = $Url; StatusCode = "Not available" }
    }
}
```

An unavailable frontend address is not necessarily a fault if that frontend process has not been started. The development frontend uses port 5173; the production preview uses port 4173.

A successful HTTP response and backend health check provide basic readiness evidence. They do not replace application-level functional testing.

## 12. MongoDB database backup

Create a separate, timestamped backup directory for each backup. Keep backups outside the project source directory and preferably on the D: drive.

The following example uses the MongoDB Database Tools installed in the verified environment:

```powershell
$ErrorActionPreference = "Stop"

$Bin = "D:\AI-Tools\MongoDB-Database-Tools\100.20.1\mongodb-database-tools-windows-x86_64-100.20.1\bin"
$Dump = Join-Path $Bin "mongodump.exe"
$BackupRoot = "D:\AI-Projects\procurement-ai-assistant-backups"

if (!(Test-Path $Dump)) {
    throw "mongodump.exe was not found."
}

if (!(Test-Path $BackupRoot)) {
    New-Item -ItemType Directory -Path $BackupRoot -Force | Out-Null
}

$BackupPath = Join-Path $BackupRoot ("mongodb-procurement-ai-" + (Get-Date -Format "yyyyMMdd-HHmmss"))

if (Test-Path $BackupPath) {
    throw "Backup destination already exists."
}

$DumpArgs = @("--uri=mongodb://127.0.0.1:27017", "--db=procurement_ai", "--gzip", "--out=$BackupPath")
& $Dump @DumpArgs

if ($LASTEXITCODE -ne 0) {
    throw "MongoDB backup failed."
}

$Files = @(Get-ChildItem $BackupPath -Recurse -File)
if ($Files.Count -eq 0) {
    throw "No backup files were created."
}

$Files | Select-Object FullName, Length
```

Review the command output and confirm that the backup files exist and have plausible non-zero sizes. Record the backup location and calculate SHA256 hashes when maintaining an evidence record.

A successful `mongodump` exit code and the presence of files are initial checks only. Validate compressed-file integrity and perform a separate test restoration before treating a backup as verified.

## 13. Test restoration and verification

Perform restoration tests into a new, separate test database. Never restore a test backup over the production database `procurement_ai`.

**Important:** The database `procurement_ai_restore_test` was already used for the restoration test recorded on 19 November 2026. Choose a new, unique name for every future test. Do not restore into an existing database.

Set the backup location and create a unique test database name in the same PowerShell session:

Before running these commands, replace `D:\PATH\TO\THE\BACKUP` with the full path to the actual backup directory. Do not use the example path literally.

```powershell
$Bin = "D:\AI-Tools\MongoDB-Database-Tools\100.20.1\mongodb-database-tools-windows-x86_64-100.20.1\bin"
$Restore = Join-Path $Bin "mongorestore.exe"
$BackupPath = "D:\PATH\TO\THE\BACKUP"
$TargetDB = "procurement_ai_restore_test_$((Get-Date).ToString("yyyyMMdd_HHmmss"))"

if (!(Test-Path $Restore)) {
    throw "mongorestore.exe was not found."
}

if (!(Test-Path $BackupPath)) {
    throw "Backup directory was not found."
}
```

Run a dry run first. This simulates the namespace mapping and does not import documents. A result showing zero restored documents during a dry run is normal.

```powershell
$RestoreArgs = @("--uri=mongodb://127.0.0.1:27017", "--gzip", "--dir=$BackupPath", "--dryRun", "--nsFrom=procurement_ai.*", "--nsTo=$TargetDB.*")
& $Restore @RestoreArgs

if ($LASTEXITCODE -ne 0) {
    throw "Restore dry run failed."
}
```

Review the dry-run output and confirm that the source namespace maps to the new test database. Only then perform the actual restoration in the same PowerShell session:

```powershell
$RestoreArgs = @("--uri=mongodb://127.0.0.1:27017", "--gzip", "--dir=$BackupPath", "--verbose", "--stopOnError", "--nsFrom=procurement_ai.*", "--nsTo=$TargetDB.*")
& $Restore @RestoreArgs

if ($LASTEXITCODE -ne 0) {
    throw "Actual restore failed."
}
```

After restoration, compare the document counts in each collection with the production database. Check the restored indexes and compare a sample of documents. Treat values such as NaN appropriately when comparing data programmatically.

### Recorded restoration test

The following results were recorded for backup `mongodb-procurement-ai-20261119-142612`:

- `procurements`: 346,018 documents restored.
- `ingestion_progress`: 70 documents restored.
- Total: 346,088 documents.
- Restore failures: zero.
- Document counts and indexes: PASS.
- Five sampled documents matched after NaN-aware comparison: PASS.

The restoration was performed in a separate test database. The production database was not changed.

Do not delete the existing test database unless it has been independently reviewed and explicit approval has been given.

## 14. Important operational notes

- Keep the original CSV source file, production MongoDB database, and existing backup files intact.
- Store project data and backups on the D: drive in accordance with the project storage arrangement.
- Use `Creation_Date_BSON` for time-based analytics. Purchase-date anomalies were identified in the source data.
- Do not use the `--drop` option with `mongorestore` for routine test restoration.
- Always map test restorations to a new database name using `--nsFrom` and `--nsTo`.
- Keep MongoDB and Ollama separate from the application start-up and shutdown operations.
- The local application addresses use `127.0.0.1`; do not expose these services to external networks without a separate security review.
- Preserve the Python virtual environment and the existing frontend dependency configuration.

## 15. Deployment scope and limitations

RUSHD AI is documented here as a locally operated application in its verified Windows environment. Successful local operation and test results do not, by themselves, establish that the system is ready for public or government production deployment.

The latest recorded quality-assurance results include:

- Backend automated tests: 100 passed.
- Playwright browser tests: 18 passed.
- Responsive-layout audit: 400 of 400 profiles passed.

These are recorded test results, not a claim that the tests have been rerun as part of this document update.

Before any external or production deployment, conduct a separate review covering authentication and authorisation, secrets management, TLS, network exposure, CORS policy, database access controls, backup retention, monitoring, performance, data governance, and operational support.

No public deployment or Git remote publication is implied by this guide. Any future deployment, publication, dependency upgrade, or change to production data requires its own review and explicit approval.

---

**End of document — RUSHD AI Operations Guide, British English.**

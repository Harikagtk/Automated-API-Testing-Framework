# Backend Setup

This backend is a FastAPI service that matches the frontend API calls.

## Routes

- POST /api/spec/analyze
- POST /api/tests/generate
- POST /api/tests/execute
- GET /api/runs
- GET /api/reports/{runId}?format=html
- GET /health

## 1) Create and activate virtual environment

Windows PowerShell:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

## 2) Install dependencies

```powershell
pip install -r requirements.txt
```

## 3) Configure environment

Copy `.env.example` to `.env` and adjust values if needed:

- MONGO_URI
- DB_NAME
- ALLOWED_ORIGINS

## 4) Run service

```powershell
uvicorn app.main:app --reload --port 8000
```

## 5) Connect frontend

In frontend `.env` set:

```env
VITE_API_BASE_URL=http://localhost:8000
```

Then run frontend as usual.

## Notes

- The executor now sends real HTTP requests to the configured `baseUrl` and uses `authHeader` and `timeoutMs` from the run config.
- If MongoDB is unavailable, the backend uses in-memory run cache fallback so the UI flow still works.
- Report endpoint supports HTML and PDF formats.

# BriefReady Frontend

Responsive React + Vite frontend for the FastAPI backend included in `backend_briefready.zip`.

## Features
- Responsive evidence-first workspace with source request editor.
- Calls the real `GET /health`, `POST /api/analyze`, `POST /api/reply/merge`, and `POST /api/brief/generate` backend routes.
- Hybrid ML + Rules, Rules-only, and optional AI modes.
- Confirmed / Unclear / Missing findings, evidence quote display, readiness summary, gaps and questions.
- Editable brief title, Markdown copy, question tone presets, and client Reply Merge change log.
- Session-only frontend state; no database or browser persistence.

## Run locally (Windows / VS Code)

1. Extract this ZIP.
2. Open the `briefready-frontend` folder in VS Code.
3. Open a terminal and run:

```bash
npm install
```

4. Copy `.env.example` to `.env` (optional; the default backend URL is `http://127.0.0.1:8000`).
5. Start the frontend:

```bash
npm run dev
```

6. Start your existing backend in a second terminal:

```powershell
cd ..\\backend
py -3.13 -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --port 8000
```

Open the Vite URL printed in the frontend terminal (normally `http://localhost:5173`).

## Backend integration
The frontend assumes the backend root is `http://127.0.0.1:8000`. Change `VITE_API_BASE_URL` in `.env` if your backend runs elsewhere. The backend CORS setting must allow the frontend origin, normally `http://localhost:5173`.

### Endpoints used
- `GET /health`
- `POST /api/analyze`
- `POST /api/reply/merge`
- `POST /api/brief/generate` is available in the API client for future extension; the current brief view uses the validated analysis response.

## Build
```bash
npm run build
```

## Important backend behavior
The supplied backend is the source of truth for extraction, validation, gaps and readiness. The UI does not fabricate analysis results. `AI` mode may fall back to ML + Rules depending on backend configuration. The backend README documents its limitations and model behavior.

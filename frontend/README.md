# BriefReady Frontend

React + Vite single-page application for the BriefReady evidence-first client briefing workspace.

## Requirements

- Node.js 22.12 or newer
- npm 10 or newer
- The BriefReady FastAPI backend running locally or deployed

## Local setup (Windows PowerShell)

From the repository root:

```powershell
cd frontend
npm ci
Copy-Item .env.example .env
# Edit .env only if your backend URL differs from the default.
npm run dev
```

Open the Vite URL shown in the terminal (normally `http://localhost:5173`).

Start the backend in a second terminal:

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

## Environment variable

`VITE_API_BASE_URL` is the backend origin, for example `http://127.0.0.1:8000`. Vite embeds this value at build time. For Render, set it to the deployed backend URL before building the Static Site.

## Production build

```bash
npm ci
npm run build
```

The generated static site is in `dist/`.

## Backend API used

- `GET /health`
- `POST /api/analyze`
- `POST /api/reply/merge`
- `POST /api/brief/generate` (available for validated brief generation)

The frontend does not perform ML inference itself. All extraction, classification, quote validation, gaps and readiness calculations come from the backend.

# BriefReady Backend

FastAPI backend for evidence-first client brief analysis.

## Local setup (Windows 11)

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --port 8000
```

- API docs: `http://127.0.0.1:8000/docs`
- Health: `http://127.0.0.1:8000/health`

The health endpoint should report `ml_model_available: true`. The bundled classifier is stored at `app/models/briefready_classifier.joblib`.

## Modes

- `ml` (default): local classifier + deterministic rules + exact-quote validation.
- `rules`: deterministic extraction only.
- `ai`: optional OpenAI-compatible provider; the normal product does not require external AI credentials.

## Main endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Health and model availability |
| POST | `/api/analyze` | Full analysis |
| POST | `/api/extract` | Extracted items and summary |
| POST | `/api/brief/generate` | Validate evidence and build brief |
| POST | `/api/reply/merge` | Merge reply and return refreshed analysis |

## Tests and deployment smoke test

```powershell
python -m pytest -q
python smoke_test.py http://127.0.0.1:8000
```

After deployment, pass the Render API URL to `smoke_test.py` to check model availability and evidence traceability.

## Render

Create a Web Service with:
- Root Directory: `backend`
- Build: `pip install -r requirements.txt`
- Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Health Check Path: `/health`

Set `APP_ENV=production`, `DEBUG=false`, `CORS_ORIGINS` to the exact frontend origin, and `MAX_INPUT_CHARS=15000`.

Keep the trained `.joblib` artifact in Git. Never commit `.env`, `.venv`, or API keys.

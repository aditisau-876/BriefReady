# BriefReady Backend

FastAPI backend for BriefReady. It combines a bundled CPU-friendly supervised text classifier (word + character TF-IDF with LinearSVC) with deterministic extraction rules and exact-quote validation. The `ml` mode does not require a hosted LLM, API key, GPU, database, or model download at runtime.

## What it does

- Classifies previously unseen client statements into nine categories: `budget`, `constraint`, `context`, `deadline`, `exclusion`, `feature`, `preference`, `question`, and `vague`.
- Adds exact-source-quote category suggestions to deterministic extraction results.
- Keeps ML-only suggestions unresolved (`unclear`) until a person reviews them.
- Uses deterministic rules for structured details such as page counts, platforms, durations, budgets and dates.
- Validates every emitted quote as an exact substring of the original message.
- Detects project decision gaps, vague terms, clarification questions and readiness.
- Supports a manual client-reply merge workflow.

The classifier is not a generative LLM. It always has a finite set of known labels; low-margin/noisy inputs may be rejected, but this is not a calibrated out-of-domain detector. Clause splitting helps with multi-part requests but does not guarantee multi-label interpretation of every complex sentence.

## Structure

```text
backend/
├── app/
│   ├── api/routes/
│   ├── core/
│   ├── data/
│   ├── engines/
│   ├── models/briefready_classifier.joblib
│   ├── schemas/
│   └── services/
├── prompts/
├── tests/
├── .env.example
├── .python-version
└── requirements.txt
```

## Local setup (Windows PowerShell)

Python 3.12 is the tested target for this repository.

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --port 8000
```

API docs: `http://127.0.0.1:8000/docs`
Health: `http://127.0.0.1:8000/health`

## Analysis modes

`POST /api/analyze` accepts:

- `ml` (default): bundled classifier + deterministic rules + evidence validation.
- `rules`: deterministic extraction only.
- `ai`: optional OpenAI-compatible chat-completions provider; if not configured or unavailable, it falls back to ML/rules and reports a warning.

Example request:

```json
{
  "text": "I need a bakery website with 4 pages. I prefer a minimalist design, but no login system. Please deliver by Friday.",
  "project_type": "auto",
  "mode": "ml"
}
```

## API endpoints

- `GET /` — API information
- `GET /health` — backend and model status
- `POST /api/analyze` — full analysis
- `POST /api/extract` — extraction summary and items
- `POST /api/brief/generate` — validates submitted items before generating a brief
- `POST /api/reply/merge` — maps client reply evidence to unresolved items

## Tests

From `backend/` with the virtual environment active:

```powershell
python -m pytest -q
```

## Render deployment

Create a Python Web Service with **Root Directory** `backend`, **Build Command** `pip install -r requirements.txt`, and **Start Command**:

```bash
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

The `.python-version` file selects Python 3.12. Set `CORS_ORIGINS` to the exact deployed frontend origin, e.g. `https://your-frontend.onrender.com`. Keep `app/models/briefready_classifier.joblib` in Git; it is loaded from disk. Never commit `.env` or `.venv`.

## Model limitations

The training data includes synthetic and manually curated examples. Its internal held-out benchmark is not a guarantee of real-world accuracy. Evaluate against independently authored, anonymised client messages. Keep paraphrases and examples from the same source/template family in the same split to reduce leakage. Exact quote validation proves only that a quote occurs in the source; it does not prove that the predicted semantic category is correct.

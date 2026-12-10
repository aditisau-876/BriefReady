# BriefReady Backend — Hybrid ML + Evidence-First Rules

FastAPI backend for BriefReady. The bundled CPU-friendly supervised classifier (word + character TF-IDF with LinearSVC) runs locally inside the backend. No hosted LLM, API key, database, GPU, or runtime model download is required for the `ml` mode.

## What the model does

- Classifies unseen client statements into one of nine learned categories: budget, constraint, context, deadline, exclusion, feature, preference, question, and vague.
- Adds exact-quote category suggestions to the extraction result.
- Splits messages into sentence/paragraph clauses, including common contrastive clauses.
- Rejects weak-margin or obviously noisy predictions where possible.

The classifier is **not a generative LLM**. It does not write a brief or invent missing facts. ML-only suggestions remain `unclear` until reviewed. The deterministic evidence validator checks that each quote is an exact substring of the original client message. Existing rules continue to extract structured details such as page counts, platforms, durations, deadlines and budgets.

## Folder layout

```text
backend/
├── app/
│   ├── models/
│   │   └── briefready_classifier.joblib
│   ├── engines/
│   │   ├── ml_classifier.py
│   │   ├── rules_engine.py
│   │   └── evidence_validator.py
│   ├── services/
│   │   └── extraction_service.py
│   └── ...
├── tests/
├── requirements.txt
└── .env.example
```

## Windows setup

Use Python 3.11 or newer (Python 3.13 is suitable).

```powershell
cd backend
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --port 8000
```

Open `http://127.0.0.1:8000/docs`.

## Analysis modes

`POST /api/analyze` accepts these modes:

- `ml` (default): bundled ML classifier + deterministic rules + evidence validation.
- `rules`: deterministic extraction only; useful as a fallback/comparison.
- `ai`: optional OpenAI-compatible provider. If unavailable, the API falls back to bundled ML + rules and reports a warning.

Example:

```json
{
  "text": "I need a bakery website with 4 pages. I prefer a minimalist design, but no login system. Please deliver by Friday.",
  "project_type": "auto",
  "mode": "ml"
}
```

The model is loaded from `app/models/briefready_classifier.joblib` once per backend worker. `/health` reports `ml_model_available` and the model's labels.

## API endpoints

- `GET /health`
- `POST /api/analyze`
- `POST /api/extract`
- `POST /api/brief/generate`
- `POST /api/reply/merge`

## Tests

```powershell
python -m pytest -q
```

## Deployment

Set the service root to `backend`, build command to `pip install -r requirements.txt`, and start command to:

```bash
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

Set `CORS_ORIGINS` to the deployed frontend origin. Keep the bundled model artifact in the repository at `app/models/briefready_classifier.joblib`; it is loaded from disk and is not downloaded at runtime.

This design avoids third-party inference charges and GPU requirements. It does **not** guarantee that a hosting provider's free tier offers unlimited uptime, memory, CPU or request volume. Check the selected host's current limits.

## Model safety and limitations

- The model always predicts among known classes internally; the integration applies a conservative margin-based rejection rule for weak predictions. This is not a calibrated probability or a perfect out-of-domain detector.
- `question` is not converted into a requirement item.
- ML-only suggestions remain unresolved (`status="unclear"`) pending review.
- A valid quote proves only that the text appears in the source; it does not prove that the model's category interpretation is correct.
- The training dataset contains synthetic/curated examples. The reported benchmark is not a guarantee of real-world accuracy. Evaluate with independently authored, anonymised client messages and keep paraphrase/template families out of the training split.
- For sentences containing multiple intents, clause splitting helps but does not guarantee full multi-label extraction. This remains a candidate for a future multi-label model.

# BriefReady

**Evidence-first client brief analysis for freelancers, students, and small teams.**

BriefReady turns an unstructured client request into a reviewable project brief. It separates explicit, source-backed information from unclear details and missing decisions. Its central rule is simple: **do not silently invent a client requirement.**

The project is a React + Vite frontend and a FastAPI backend. The backend bundles a small supervised text-classification model and combines it with deterministic extraction rules and exact-quote validation. The default ML workflow does not call a paid LLM API and does not require a GPU or database.

## Core capabilities

- **Hybrid ML + Rules analysis:** classifies client statements into budget, constraint, context, deadline, exclusion, feature, preference, question, or vague.
- **Evidence-first extraction:** each emitted item carries a literal quote from the supplied client message.
- **Evidence validation:** quotes are checked against the original source text. ML-only suggestions remain unclear until reviewed.
- **Assumption Firewall:** unconfirmed details are kept separate from validated confirmed requirements.
- **Decision-gap checklist:** project-type packs identify decisions that still need answers.
- **Vague-term translator:** flags underspecified terms and suggests clarification questions.
- **Readiness indicator:** summarises how many checklist decisions have been settled.
- **Reply Merge:** lets a user paste a client's reply and maps explicit answers to unresolved fields.
- **Brief editor:** presents confirmed items, unresolved items, and the decision checklist in a copyable project brief.
- **Fallback mode:** rules-only analysis remains available if the bundled classifier cannot load.

## What the ML model is—and is not

The bundled artifact at `backend/app/models/briefready_classifier.joblib` is a supervised text classifier built with word/character TF-IDF features and LinearSVC. It predicts one category for a statement. It is **not** a generative language model and does not independently write project specifications.

The extraction pipeline splits input into clauses where possible, uses the classifier to suggest categories, and retains deterministic rules for structured details. A single clause can contain multiple intents, and the current single-label classifier cannot guarantee that every intent in every complex sentence will be found. The model's internal benchmark is not a promise of real-world accuracy; it must be evaluated against independently authored, anonymised client messages.

## Repository structure

```text
BriefReady/
├── README.md
├── .gitignore
├── backend/
│   ├── .python-version
│   ├── .env.example
│   ├── requirements.txt
│   ├── app/
│   │   ├── api/routes/
│   │   ├── core/
│   │   ├── data/
│   │   ├── engines/
│   │   ├── models/briefready_classifier.joblib
│   │   ├── schemas/
│   │   └── services/
│   └── tests/
└── frontend/
    ├── .node-version
    ├── .env.example
    ├── package.json
    ├── package-lock.json
    └── src/
```

## Requirements

- Python 3.12 (selected in `backend/.python-version`)
- Node.js 22.16.0 or newer (selected in `frontend/.node-version`)
- npm
- Git (for deployment)

No database is configured in this MVP. Frontend state is session-only and is not persisted after the browser session/reload. No external AI credentials are needed for the default `ml` mode.

## Run locally on Windows 11

### 1. Clone or extract the repository

Open the project root in VS Code. Use two terminals: one for the backend and one for the frontend.

### 2. Start the backend

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --port 8000
```

Backend URLs:

- API root: `http://127.0.0.1:8000/`
- Health: `http://127.0.0.1:8000/health`
- Swagger docs: `http://127.0.0.1:8000/docs`

The health response should include `ml_model_available: true` when the bundled artifact loads successfully.

### 3. Start the frontend

In a second terminal, from the repository root:

```powershell
cd frontend
npm ci
Copy-Item .env.example .env
npm run dev
```

Open the Vite URL printed in the terminal, usually `http://localhost:5173`.

`frontend/.env` should contain:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

If you change this value, restart the Vite dev server.

## API overview

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | API information |
| GET | `/health` | Backend and model health |
| POST | `/api/analyze` | Full analysis: items, gaps, vague terms, questions, readiness and brief |
| POST | `/api/extract` | Extracted project type, summary, items and warnings |
| POST | `/api/brief/generate` | Validate supplied evidence and build a brief |
| POST | `/api/reply/merge` | Merge a pasted client reply into unresolved items |

Example `/api/analyze` request:

```json
{
  "text": "I need a website for my bakery with 4 pages. I prefer a minimalist design, but I do not need a login system. Please deliver by Friday.",
  "project_type": "auto",
  "mode": "ml"
}
```

Supported analysis modes:

- `ml` (default): bundled classifier + deterministic rules + quote validation.
- `rules`: deterministic extraction only.
- `ai`: optional OpenAI-compatible provider configured with `AI_BASE_URL`, `AI_API_KEY`, and `AI_MODEL`; when unavailable, the backend falls back to the local ML/rules pipeline and returns a warning.

## Run backend tests

From the `backend/` directory with its virtual environment active:

```powershell
python -m pytest -q
```

## Deploy on Render

Deploy the frontend and backend as **two separate Render services** connected to the same Git repository. Render's dashboard supports a root directory for monorepos, so each service can build from its own subfolder. See the official [FastAPI deployment guide](https://render.com/docs/deploy-fastapi), [Static Sites guide](https://render.com/docs/static-sites), and [first-deploy guide](https://render.com/docs/your-first-deploy).

### A. Deploy the backend API

1. Push the complete repository to GitHub/GitLab/Bitbucket.
2. In Render, choose **New → Web Service** and connect the repository.
3. Configure:

   | Setting | Value |
   |---|---|
   | Name | `briefready-api` (or your choice) |
   | Runtime | Python 3 |
   | Root Directory | `backend` |
   | Build Command | `pip install -r requirements.txt` |
   | Start Command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
   | Health Check Path | `/health` |

4. Add these environment variables in Render:

   | Key | Value |
   |---|---|
   | `APP_NAME` | `BriefReady` |
   | `APP_ENV` | `production` |
   | `DEBUG` | `false` |
   | `CORS_ORIGINS` | `https://YOUR-FRONTEND.onrender.com` |
   | `MAX_INPUT_CHARS` | `15000` |
   | `AI_PROVIDER` | `none` |

   Replace the CORS value after you know the frontend's final Render URL. Do not add a trailing slash. If you also want local development to work against the deployed API, use a comma-separated list such as `https://YOUR-FRONTEND.onrender.com,http://localhost:5173`.

5. Deploy. When it is live, open `https://YOUR-API.onrender.com/health`. Confirm that the response reports `status: ok` and `ml_model_available: true`.

The `.python-version` file in `backend/` selects Python 3.12. Keep the model artifact in Git at `backend/app/models/briefready_classifier.joblib`; it is loaded from that file at runtime.

### B. Deploy the frontend

1. In Render, choose **New → Static Site** and connect the same repository.
2. Configure:

   | Setting | Value |
   |---|---|
   | Name | `briefready-frontend` (or your choice) |
   | Root Directory | `frontend` |
   | Build Command | `npm ci && npm run build` |
   | Publish Directory | `dist` |

3. Add this environment variable:

   | Key | Value |
   |---|---|
   | `VITE_API_BASE_URL` | `https://YOUR-API.onrender.com` |

   Replace the value with the actual backend URL from step A. Vite reads this variable at build time, so save it and trigger a new deploy after changing it.

4. Deploy the static site. Copy its final `https://YOUR-FRONTEND.onrender.com` URL.
5. Return to the backend Web Service → Environment and set `CORS_ORIGINS` to that exact frontend origin. Save and redeploy the backend.

### C. Verify the deployed app

1. Open the frontend URL.
2. Confirm the API health indicator loads.
3. Analyse a new client request in `Hybrid ML + Rules` mode.
4. Check that the response contains source quotes and that ML-only suggestions remain under review rather than being treated as confirmed facts.
5. Test Reply Merge with a client reply.

### Free-tier note

Render currently offers free deployment options for web services and static sites, but free web services spin down after 15 minutes without inbound traffic and may take time to start again on the next request. Free compute also has resource and usage limits. This app avoids paid model inference, but free hosting does not mean guaranteed always-on uptime or unlimited traffic. Check Render's current [free instance limitations](https://render.com/docs/your-first-deploy) before a demo or judging session.

## Environment variables

### Backend (`backend/.env`)

| Variable | Purpose |
|---|---|
| `APP_NAME` | API display name |
| `APP_ENV` | Environment label |
| `DEBUG` | FastAPI debug flag |
| `CORS_ORIGINS` | Comma-separated allowed frontend origins |
| `MAX_INPUT_CHARS` | Maximum accepted client-message length |
| `AI_BASE_URL`, `AI_API_KEY`, `AI_MODEL` | Optional external AI provider; not needed for local ML mode |
| `AI_TIMEOUT_SECONDS` | Optional AI request timeout |

### Frontend (`frontend/.env`)

| Variable | Purpose |
|---|---|
| `VITE_API_BASE_URL` | Backend API origin; embedded at frontend build time |

Never commit `.env`, API keys, or virtual environments. The trained `.joblib` model is an application runtime asset and should remain in the repository.

## Project status and limitations

This repository includes the frontend and backend source, bundled model, configuration examples, and backend tests. Before a public release, complete a fresh frontend production build, test the deployed frontend/backend together, evaluate the model on an independent real-world challenge set, and review privacy/security requirements for the intended users. The current application does not have user accounts, database persistence, client integrations, or guaranteed multi-label extraction for complex clauses.

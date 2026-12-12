# BriefReady

**Never guess the brief.**

BriefReady turns unstructured client requests from chats, emails, and DMs into a reviewable project brief. It separates source-backed statements from unclear details and missing decisions so freelancers, small agencies, and students can clarify scope before quoting or starting work.

Its core principle is:

> Every confirmed fact must be traceable to the client's words. Unclear details remain unresolved. Suggested options are never silently inserted into the brief.

## What it does

- **Hybrid ML + Rules analysis:** a bundled CPU-friendly text classifier suggests categories while deterministic rules capture structured details.
- **Evidence-Lock:** every extracted item carries an exact quote copied from the original request or client reply.
- **Evidence validation:** the backend verifies that each quote is a literal substring of the corresponding source text. Invalid or absent quotes are downgraded to unclear.
- **Assumption Firewall:** only confirmed items with passed evidence validation appear as confirmed brief requirements.
- **Decision-gap packs:** project-specific checklists surface missing decisions for websites, mobile apps, logos, videos, content writing, and general projects.
- **Vague-term translator:** flags terms such as “modern”, “premium”, “quickly”, and “user-friendly”, then offers clarification prompts.
- **Potential scope-conflict warnings:** highlights when one statement appears to request a capability while another excludes it. Conflicts are surfaced for human review, never auto-resolved.
- **Readiness gate:** reports the proportion of blocking decisions settled.
- **Clarification questions:** generates questions from open checklist items and vague terms.
- **Reply Merge:** extracts explicit answers from a pasted client reply, preserves reply provenance, and refreshes the brief, gaps, questions, and readiness result.
- **Markdown export:** copy or download the generated brief as a `.md` file.
- **Local project library:** save, reopen, create, and delete projects in this browser without creating an account.
- **Workspace backup:** export saved projects as JSON and import that backup in another browser or device.
- **Deployment automation:** use the included `render.yaml` Blueprint or deploy services manually; GitHub Actions runs backend tests and the frontend build on pushes and pull requests.
- **Fallback mode:** deterministic Rules mode remains available if the model artifact cannot load.

## The model

The backend bundles `backend/app/models/briefready_classifier.joblib`, a supervised text classifier using word/character TF-IDF features and LinearSVC.

It is:
- A small, local inference artifact.
- CPU-compatible; no GPU or hosted inference API is needed.
- Loaded from the repository at backend startup/on first prediction.
- A single-label statement classifier, not a generative LLM.

The classifier suggests a category; it does not prove that a sentence is true or complete. Rule extraction and exact-quote validation remain separate. Complex clauses can contain multiple intents, and the current classifier cannot guarantee complete multi-label extraction from every sentence.

The model's internal held-out benchmark is not a guarantee of real-world accuracy. Evaluate against independently authored, anonymised client messages before making public accuracy claims.

## Architecture

```text
React + Vite frontend
        |
        | HTTP / JSON
        v
FastAPI backend
        |
        +--> Deterministic rules engine
        |
        +--> Bundled TF-IDF + LinearSVC classifier
        |
        +--> Exact-quote evidence validator
        |
        +--> Vague-term + conflict detection
        |
        +--> Project decision packs
        |
        +--> Questions + readiness + brief builder
        |
        +--> Reply Merge
```

The default analysis mode is `ml` (hybrid ML + Rules). `rules` mode is available as a deterministic fallback. `ai` mode is optional and requires an OpenAI-compatible provider; it is not required for the normal product flow.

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
│   │   ├── core/config.py
│   │   ├── data/
│   │   │   ├── decision_packs.json
│   │   │   └── vague_lexicon.json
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

- Python 3.12
- Node.js 22.16.0 or compatible newer 22.x release
- npm
- Git (for deployment)

No authentication or server-side project database is configured. Projects are stored in this browser's local storage only when the user chooses **Save project**. Use the workspace JSON backup to move projects between browsers. Browser local storage is not encrypted; avoid saving highly sensitive client data on shared devices. The backend processes analysis requests in memory and does not intentionally persist pasted client messages. Review hosting and privacy requirements before submitting confidential client material.

## Run locally on Windows 11

Open the project root in VS Code. Use two terminals.

### 1. Backend

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --port 8000
```

Backend endpoints:
- API root: `http://127.0.0.1:8000/`
- Health: `http://127.0.0.1:8000/health`
- Swagger docs: `http://127.0.0.1:8000/docs`

The health response should include `"ml_model_available": true`.

### 2. Frontend

In a second terminal:

```powershell
cd frontend
npm ci
Copy-Item .env.example .env
npm run dev
```

Open the Vite URL, usually `http://localhost:5173`.

`frontend/.env`:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Restart Vite after changing environment variables.

## API overview

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/` | API information |
| `GET` | `/health` | API and model availability |
| `POST` | `/api/analyze` | Full analysis: items, gaps, questions, readiness and brief |
| `POST` | `/api/extract` | Extract items and summary |
| `POST` | `/api/brief/generate` | Validate submitted evidence and build a brief |
| `POST` | `/api/reply/merge` | Merge client reply and return refreshed analysis state |

### Example analysis request

```json
{
  "text": "I need a website for my bakery with 4 pages. I prefer a minimalist design, but I do not need a login system. Please deliver by Friday.",
  "project_type": "website",
  "mode": "ml"
}
```

Supported `project_type` values:
- `auto`
- `website`
- `mobile_app`
- `logo`
- `video`
- `content_writing`
- `general`

The frontend's mobile-app selection maps to `mobile_app`. The backend also accepts common aliases such as `app`.

Supported modes:
- `ml`: bundled classifier + deterministic rules + evidence validation (default).
- `rules`: deterministic extraction only.
- `ai`: optional configured external provider; falls back to the local hybrid path if unavailable and returns a warning.

### Reply Merge

`POST /api/reply/merge` accepts:
- `original_text`
- `reply_text`
- `unresolved_items`
- `existing_items`

The response includes updated items plus refreshed `gaps`, `questions`, `readiness`, and `brief`, so the frontend can replace stale analysis state. Reply evidence is labelled `client_reply`.

## Tests and quality checks

From `backend/` with the virtual environment active:

```powershell
python -m pytest -q
```

The current backend test suite contains 32 tests covering:
- Health endpoint and model availability.
- Default ML and rules modes.
- Exact quote and displayed-value traceability; fabricated or paraphrased values are downgraded.
- ML prediction on unseen wording.
- Negation/exclusion handling.
- Project-type aliases.
- Readiness calculation.
- Reply Merge updates, field matching, preservation of additional reply facts, and refreshed gap state.
- Decision-pack field alias matching (for example, page-count evidence settling the pages gap).
- Potential scope-conflict warnings and human-review safeguards.

Frontend JSX/JavaScript syntax transpilation and the local workspace-store save/open/delete/import/export smoke test passed. A full `npm ci`/Vite production build could not be completed in the authoring environment because dependency installation timed out; run `npm ci && npm run build` locally before release. The included GitHub Actions workflow performs this build on GitHub-hosted runners.

## Deploy on Render

Deploy the backend as a Web Service and the frontend as a Static Site from the same Git repository. A `render.yaml` Blueprint is included at the repository root. In Render, choose **New → Blueprint**, connect the repository, and review the two services before applying. The Blueprint uses the service names `briefready-api` and `briefready-frontend`; if you change either name or use a custom domain, update `VITE_API_BASE_URL` and `CORS_ORIGINS` accordingly. You can also create the services manually using the steps below.

### A. Backend Web Service

1. Push the repository to GitHub.
2. In Render, choose **New → Web Service** and connect the repository.
3. Set:

| Setting | Value |
|---|---|
| Name | `briefready-api` |
| Runtime | Python |
| Root Directory | `backend` |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Health Check Path | `/health` |

4. Add environment variables:

| Key | Value |
|---|---|
| `APP_NAME` | `BriefReady` |
| `APP_ENV` | `production` |
| `DEBUG` | `false` |
| `CORS_ORIGINS` | `https://YOUR-FRONTEND.onrender.com` |
| `MAX_INPUT_CHARS` | `15000` |
| `AI_PROVIDER` | `none` |

5. Deploy and open `https://YOUR-API.onrender.com/health`. Confirm the response says `status: ok` and `ml_model_available: true`.

The model artifact must remain committed at `backend/app/models/briefready_classifier.joblib`. Do not put it in `.gitignore`.

### B. Frontend Static Site

1. In Render, choose **New → Static Site** and connect the same repository.
2. Set:

| Setting | Value |
|---|---|
| Name | `briefready-frontend` |
| Root Directory | `frontend` |
| Build Command | `npm ci && npm run build` |
| Publish Directory | `dist` |

3. Add:

| Key | Value |
|---|---|
| `VITE_API_BASE_URL` | `https://YOUR-API.onrender.com` |

4. Deploy. Copy the actual frontend URL.
5. Return to the backend service's Environment settings and set `CORS_ORIGINS` to the exact frontend origin. Save and redeploy the backend.

### C. Deployment verification

1. Open the frontend URL.
2. Confirm the backend connection indicator is online.
3. Submit a new client request in Hybrid ML + Rules mode.
4. Check that evidence quotes are exact and ML-only suggestions remain unresolved.
5. Test a request containing a potential contradiction.
6. Test Reply Merge and verify that the brief and readiness score refresh.
7. Download the Markdown brief.

### Free hosting note

The default ML workflow avoids paid model APIs and GPU inference. Hosting still depends on Render's current free-tier CPU, RAM, usage, and cold-start limits. Free web services may sleep after inactivity and take time to wake. Confirm the current Render plan limits before a public demo.

## Environment variables

### Backend

| Variable | Purpose |
|---|---|
| `APP_NAME` | API display name |
| `APP_ENV` | Environment label |
| `DEBUG` | Debug flag |
| `CORS_ORIGINS` | Comma-separated allowed frontend origins |
| `MAX_INPUT_CHARS` | Maximum request text length |
| `AI_BASE_URL` | Optional OpenAI-compatible API base URL |
| `AI_API_KEY` | Optional provider key; keep secret |
| `AI_MODEL` | Optional provider model name |
| `AI_TIMEOUT_SECONDS` | Optional provider timeout |

### Frontend

| Variable | Purpose |
|---|---|
| `VITE_API_BASE_URL` | Backend origin embedded at build time |

Never commit `.env` files, API keys, virtual environments, or `node_modules`. The `.joblib` classifier is a required runtime asset and must remain in the repository.

## Current limitations / next development steps

- Saved project data is local to one browser profile until exported; there is no cloud sync or cross-device collaboration.
- Local storage is not encrypted. Do not use the local project library for highly sensitive client material on shared devices.
- The classifier is single-label. A sentence containing several independent intents may need multi-label or better clause-level handling.
- Rules and model suggestions are conservative; indirect phrasing may remain unresolved.
- Reply Merge currently updates fields it can match to explicit deterministic extraction patterns. Some checklist answers may remain unresolved for manual review.
- There is no authentication, API rate limiting, database persistence, collaboration, or cross-device project history. Do not expose confidential client data through a public deployment until appropriate access controls and privacy review are added.
- No external email/WhatsApp integration is configured.
- The optional external AI mode is not needed for the default workflow.
- Run an independent real-world challenge evaluation before publishing model accuracy claims.

BriefReady is designed to help people clarify client scope, not replace client confirmation or professional judgement.

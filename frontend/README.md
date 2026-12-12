# BriefReady Frontend

React + Vite interface for the BriefReady FastAPI backend.

## Local setup

```powershell
cd frontend
npm ci
Copy-Item .env.example .env
npm run dev
```

Set `VITE_API_BASE_URL=http://127.0.0.1:8000` in `.env`. Restart Vite after changing environment variables.

## Local project library

Use **Save project** in the top bar to store the current client request, analysis, reply merge state, and brief edits in this browser. Open **Projects** to reopen or delete saved work, create a new project, or export/import a JSON workspace backup.

Project data stays in browser local storage; it is not synced to the backend or another device. Local storage is not encrypted. Do not save sensitive client data on a shared browser profile. Export backups and keep them in a secure location.

## Production build

```powershell
npm ci
npm run build
```

The production output is written to `dist/`.

## Render Static Site

- Root Directory: `frontend`
- Build Command: `npm ci && npm run build`
- Publish Directory: `dist`
- Environment variable: `VITE_API_BASE_URL=https://YOUR-API.onrender.com`

After deploying the frontend, set the backend's `CORS_ORIGINS` to the exact frontend URL and redeploy the API.

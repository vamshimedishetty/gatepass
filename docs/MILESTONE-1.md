# Milestone 1 — Foundation

## Purpose

Prove the minimum working system: a React frontend and a FastAPI backend
running locally, with the frontend confirming backend health. Nothing else.

## Features completed

- Project structure: `frontend/`, `backend/`, `docs/`, root `README.md`,
  `.gitignore` (node_modules, venv, `.env` excluded).
- Backend: FastAPI app with `GET /api/health` (alias `GET /health`)
  returning status, service name, version, UTC timestamp. CORS allows
  `http://localhost:5173` and `http://127.0.0.1:5173`.
- Frontend: React + TypeScript + Vite + Tailwind + Lucide + React Router.
  Professional landing screen (background `#F8FAFC`, primary `#2563EB`)
  with a backend connection indicator polling `/api/health` every
  5 seconds via the Vite dev proxy. States: checking / connected /
  not reachable, with endpoint, service, version, last-checked time.
- Backend tests: pytest health-endpoint tests.
- `.env.example` files with no secrets.

## Not included (by design)

Database models, PostgreSQL setup, QR generation, Excel import,
authentication, dashboard, scanner. These are Milestones 2+.

## Acceptance criteria

1. Backend starts with `uvicorn app.main:app --reload --port 8000`.
2. `GET http://127.0.0.1:8000/api/health` returns HTTP 200 and
   `"status": "ok"`.
3. Frontend `npm install` completes and `npm run build` succeeds.
4. `npm run dev` serves http://localhost:5173 and the landing screen
   shows "Backend connected" while the backend is running.
5. Stopping the backend flips the indicator to "Backend not reachable"
   within ~5 seconds; restarting flips it back.
6. `python -m pytest -q` passes in `backend/`.

## Known limitations

- Local development only; no deployment, HTTPS, or auth yet. Camera
  scanning later will require HTTPS on real phones.
- Health status is polled, not pushed; up to 5 seconds of lag.
- Landing-page feature cards describe future milestones; they are not
  functional features.
- Versions verified on Node 24 / Python 3.12; Windows steps assume
  Node 20+ / Python 3.11+.

## Suggested Git commit

```
feat(milestone-1): React + FastAPI foundation with health check
```

## Next milestone

Milestone 2 — Database and Team Management: PostgreSQL, schema design
explained before implementation, migrations, team APIs (1-4 members,
exactly one leader), basic team screens. Starts only on instruction.

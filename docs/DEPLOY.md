# Deploy guide (Milestone 10 prep — nothing deployed yet)

Target: frontend on **Vercel** (HTTPS, so phone cameras work), backend on
**Render or Railway**, database stays **Supabase PostgreSQL**.

## 1. Backend — Render (config: `render.yaml` at repo root)

1. Push this project to a private GitHub repo (`.env` is gitignored — verify
   with `git status` before the first push; no secrets in code).
2. Render dashboard → New → Blueprint → pick the repo. It reads `render.yaml`.
3. Fill the dashboard env vars: `DATABASE_URL` (Supabase session pooler,
   `postgresql+psycopg://...`), `AUTH_SECRET` (long random, different from
   local is fine), `FRONTEND_ORIGIN` (your Vercel URL, step 2 below),
   `EVENT_*`, and SMTP vars only if/when `MAIL_MODE=smtp`.
4. Deploy. Start command runs `alembic upgrade head` then uvicorn on `$PORT`.
5. Check `https://<your-api>.onrender.com/api/health` → `"status":"ok"`.
6. Create the first admin against production DB: run locally with production
   `DATABASE_URL` in a temporary `.env`, `python scripts/create_admin.py`,
   then delete that temporary file. Never commit it.

Railway alternative: New Project → Deploy from GitHub, root directory
`backend` (uses `backend/railway.json` / `Procfile`), same env vars.

Free-tier warning: Render free services sleep when idle — first request can
take ~30–60 s. On event day, open the health URL 15 minutes before gates,
or use a paid instance for the event weekend. Railway usage-based billing
avoids sleep but watch the bill.

## 2. Frontend — Vercel (config: `frontend/vercel.json`)

1. Vercel → Add New Project → same repo, **Root Directory: `frontend`**.
2. Environment variable: `VITE_API_BASE_URL=https://<your-api>.onrender.com`
   (no trailing slash). This is baked in at build time — redeploy after
   changing it.
3. Deploy, note the URL `https://<your-app>.vercel.app`.
4. Back on Render, set `FRONTEND_ORIGIN=https://<your-app>.vercel.app`
   (and `CORS_ORIGINS` if you add a custom domain), redeploy backend.
5. Open the Vercel URL on a phone: login, scanner camera permission must
   work because the page is HTTPS. Camera never works over plain HTTP
   except localhost.

## 3. Email sending (only when organisers approve)

Default `MAIL_MODE=mock` records sends without sending. To really send:
set `MAIL_MODE=smtp`, `SMTP_HOST/PORT/USERNAME/PASSWORD/FROM` on Render.
Use a dedicated mailbox/app password, never a personal main password.
Test with one dummy team (your own email) via Resend before bulk send.
Gmail SMTP has daily limits (~500/day) — fine for typical hackathon sizes,
but a transactional provider is safer for large sends.

## 4. Backup / restore

```powershell
cd backend
.venv\Scripts\Activate.ps1
python scripts\backup_db.py            # writes backups\gatepass-backup-<time>.json
python scripts\restore_db.py backups\gatepass-backup-<time>.json
```

Backup before: bulk email send, event day start, any manual DB edit.
Backups contain leader contacts + QR tokens — keep private, never commit.
Restore refuses a non-empty DB unless `--force` (throwaway DBs only).
Supabase also has its own dashboard backups on paid plans; the JSON export
works on the free plan.

## 5. Event-day ops

- Supabase free projects pause after inactivity: open the dashboard and run
  the app a few times in the week before the event; check it is not paused
  the day before.
- Volunteers use their own mobile data; do not depend on venue Wi-Fi.
- Keep the bulk-download ZIP + a printed team list at the gate as the
  no-internet fallback, plus supervisor manual admission when back online.

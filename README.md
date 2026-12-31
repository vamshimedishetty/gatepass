# GatePass

QR-based entry management for a 24-hour hackathon (March 2027).
Built incrementally, one milestone at a time.

**Current status: Milestone 13 — Food Coupons (complete).**
Teams and participants are stored in Supabase cloud PostgreSQL through the
FastAPI backend. Each team gets exactly one active QR entry pass (token
only, no personal data in the QR) with PNG/PDF downloads. Registration
Excel/CSV can be imported with preview, column mapping, validation, and
duplicate-import protection; QR passes bulk-generate for all teams. The
scanner page reads passes by camera, image upload, or manual paste,
shows members with real entry status, and confirms individual entry
(partial teams welcome; duplicates blocked in the database, safe under
simultaneous scans). The dashboard shows live counts, team search/filter,
recent activity, and the attendance list. Login is required: admin does
everything (including permanent user deletion with attendance/audit
history preserved and anonymized), supervisor gets scanner + dashboard,
volunteer gets scanner only; the backend enforces roles on every API and attendance records the
logged-in volunteer's identity. Exit/re-entry is individual with an
admin on/off + IST time-window rule and live occupancy counts;
supervisors can manually admit with a recorded reason; admin can edit
teams/members/leader, cancel registrations, revoke/reissue QR passes;
every such action lands in the audit log. The Distribution page verifies
leader contacts, bulk-generates passes, one-click emails leaders
(mock mode by default — nothing real sent until MAIL_MODE=smtp), opens
manual WhatsApp links, tracks every delivery with resend, and bulk-
downloads all passes as a ZIP. Deployed live for demo (Vercel frontend + Render backend, see docs/DEPLOY.md);
rehearsal steps are in docs/REHEARSAL-CHECKLIST.md. The interface is a light cyberpunk theme (React Bits style, adapted
in-house): sidebar on desktop, bottom nav on phone, spotlight dashboard
cards, neon scanner frame — UI only, no functionality change
(docs/MILESTONE-12.md). Communication is
announcements + help alerts + team notes (no group chat): admin/supervisor
post announcements that banner on every volunteer's screen (15s polling,
mark-read), volunteers raise categorized help requests from the Scanner
page that alert on the admin Dashboard until resolved, and admin can pin
a note on a team that the volunteer sees in red when scanning its QR. Food coupons (Milestone 13,
docs/MILESTONE-13.md): separate food QR per member sent to the team
leader as one PDF; admin adds every meal session manually in IST
(for example Lunch Day 1, Dinner, Breakfast, Lunch Day 2; overlaps
blocked so only one meal is open at a time); scanner Food mode auto-redeems the currently open
meal on scan with no ticking, duplicate scans are blocked in the
database, remaining meals are shown, supervisor override needs a
reason and is audit-logged, and an only-entered-members toggle can
require gate check-in before food. Admin can delete an unredeemed meal
session; a meal with redemptions cannot be deleted (history preserved,
deactivate instead). Dashboard shows per-meal counts.

## First admin setup (Milestone 8, one time)

1. In `backend/.env` add a long random `AUTH_SECRET` (see `.env.example`).
2. Run `alembic upgrade head`, then `python scripts/create_admin.py` and
   follow the prompts (password is typed hidden, never stored in code).
3. Start backend + frontend, open http://localhost:5173/login, login as
   admin, then use the **Users** page to create supervisor/volunteer
   accounts.

## Stack

- Frontend: React, TypeScript, Vite, Tailwind CSS, Lucide React, React Router
- Backend: Python, FastAPI, SQLAlchemy, Pydantic, Alembic
- Database: PostgreSQL on Supabase (cloud only, no local install)

## Prerequisites

- Node.js 20+ and npm
- Python 3.11+
- A free Supabase account/project
- Git

## One-time Supabase setup

1. Go to supabase.com, sign in, create a new project (name it e.g.
   `gatepass`). Save the database password somewhere safe — never
   share it, never commit it.
2. In the project, click **Connect** (top) -> **Direct** tab -> copy the
   **Session pooler** connection string. It looks like
   `postgresql://postgres.xxxx:[PASSWORD]@aws-0-....pooler.supabase.com:5432/postgres`
3. In `backend`, copy `.env.example` to `.env`, paste the string as
   `DATABASE_URL`, replace `[PASSWORD]` with your database password, and
   change the start from `postgresql://` to `postgresql+psycopg://`.

## Run on Windows (PowerShell)

Open two PowerShell terminals in the unzipped project folder.

### Terminal 1 — Backend (first time includes migration)

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
notepad .env
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

Edit `.env` in Notepad with your Supabase session-pooler string (step 3
above), save, then run the migration. `alembic upgrade head` creates the
`teams`, `participants`, `qr_passes`, `import_history`, and
`attendance_records` tables in Supabase. On later runs you only need
activate + uvicorn.

If PowerShell blocks the activate script, run once:
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

Check: http://127.0.0.1:8000/api/health shows `"status": "ok"`, and
http://127.0.0.1:8000/api/teams shows `[]` before any team is added.

### Terminal 2 — Frontend

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.
- **Open Teams**: add a test team (1–4 members, one leader), generate its
  QR pass, download PNG/PDF. Generating again returns the same pass.
- **Import Excel**: upload a registration sheet (try the files in
  `templates/`), check the preview and column mapping, then import.
  Click **Generate QR for all teams** to create every pass at once.
- **Scanner**: start the camera and scan a pass, or upload the pass PNG,
  or paste the QR text. Verify college IDs, tick who is present, enter
  your volunteer name, tap **Confirm Entry**. Already-entered members are
  locked. Scanning alone admits nobody.
- **Dashboard**: live totals (teams, participants, passes, checked in,
  yet to arrive, partial/full teams), search + status filter, recent
  activity, attendance list with IST times. Auto-refreshes.

### Backend tests

```powershell
cd backend
.venv\Scripts\Activate.ps1
python -m pytest -q
```

## Project structure

```
gatepass/
    frontend/     React + TypeScript + Vite app (/teams, /import, /scanner, /dashboard)
    templates/    Blank import templates, headers only (both formats)
    backend/      FastAPI app, Alembic migrations, tests
    docs/         Milestone notes and acceptance criteria
```

## Environment variables

`backend/.env` holds `DATABASE_URL` (Supabase session pooler, with password)
and optional `FRONTEND_ORIGIN`. Never commit `.env` or share the password.

See `docs/MILESTONE-11.md` for acceptance criteria and known limitations.

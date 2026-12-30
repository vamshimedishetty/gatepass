# Milestone 10 — Distribution & Deploy Prep

## Built
- **Verify list** (`/distribution`, admin only): every team with leader
  email/phone, QR status, ready flags, issues (missing email/WhatsApp,
  cancelled, no QR), latest email/WhatsApp delivery status.
- **Bulk generate** QR for all active teams (idempotent).
- **One-click email** to all leaders with PNG+PDF pass attached.
  `MAIL_MODE=mock` is the default: recorded as `mock_sent`, nothing sent.
  Real sending needs `MAIL_MODE=smtp` + `SMTP_*` in `backend/.env`
  (see `.env.example`). Failures recorded per team, batch never crashes;
  missing leader email = `skipped`.
- **WhatsApp manual**: per-team button opens `wa.me/<number>` with the
  pass message prefilled (10-digit Indian numbers get 91 prefix). Admin
  attaches the PNG/PDF before sending — WhatsApp links cannot attach files.
- **Delivery tracking**: `pass_deliveries` table (migration `0007`),
  append-only history, resend per team, history table on the page,
  audit-log entries for bulk generate/send/WhatsApp/ZIP.
- **Bulk download ZIP**: PNG + PDF per active team + `manifest.csv`.
- **Deploy prep (nothing deployed)**: `frontend/vercel.json`,
  `render.yaml`, `backend/railway.json` + `Procfile`, `VITE_API_BASE_URL`
  support, `CORS_ORIGINS` env, `docs/DEPLOY.md`,
  `docs/REHEARSAL-CHECKLIST.md`, backup/restore scripts
  (`backend/scripts/backup_db.py`, `restore_db.py`).

## Acceptance / test evidence
- Pytest 53 passed (46 old + 7 new distribution: verify flags, bulk
  generate, mock send all, resend history, WhatsApp link normalization,
  missing number 422, bulk ZIP contents, volunteer 403).
- Real PostgreSQL live: `alembic upgrade head` rc 0, health 1.0.0,
  50 teams created, bulk QR 50, mock send 50 in ~3.3 s (PNG+PDF rendered
  per mail), bulk ZIP 101 files / 2.2 MB in ~3.2 s, verify statuses
  correct, backup JSON written (50 teams/deliveries), restore correctly
  refused a non-empty DB.
- Frontend `npm run build` succeeded (chunk-size warning only).
- No real email/WhatsApp sent anywhere; no deployment performed.

## Known limitations
- WhatsApp is manual link + manual attachment (no WhatsApp Business API).
- Email delivery tracking = SMTP accept/mock record, not open/bounce tracking.
- Restore into a fresh DB only (guarded); test a restore before event day.
- Render free tier sleeps; wake backend before gates or pay for event days.
- Not yet run on the deployment Supabase — happens with `alembic upgrade head`.

## Suggested commit
`feat(milestone-10): pass distribution, delivery tracking, deploy prep`

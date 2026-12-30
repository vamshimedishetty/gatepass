# Milestone 3 — QR Generation

## Built
- `qr_passes` table (Alembic migration `0002_qr_passes`): id, team_id FK
  (cascade delete), unique unpredictable token, is_active, created_at,
  revoked_at. A partial unique index guarantees **exactly one active QR
  per team** at the database level, even under simultaneous requests.
- QR payload is `GATEPASS:v1:<token>` only (legacy `HACKENTRY:v1:` passes
  issued before the GatePass rename remain readable) — no team/personal data in
  the QR. The backend identifies the team by token after a scan.
- Regenerating returns the same active pass (200); first generation is 201.
  Downloading a pass also creates it if missing, so links never dead-end.
- APIs:
  - `POST /api/teams/{id}/qr-pass` — generate (or return existing) pass
  - `GET /api/teams/{id}/qr-pass` — active pass, 404 if not generated
  - `GET /api/teams/{id}/qr-pass.png` — mobile-friendly pass image
  - `GET /api/teams/{id}/qr-pass.pdf` — printable A4 pass
  - `GET /api/qr-lookup/{token}` — volunteer view: team, registration ID,
    college, leader, member count, members with entry status.
    **No phone/email.** Invalid or revoked token returns 404.
- Pass design (PNG via qrcode + Pillow, PDF via ReportLab): event name,
  team name, registration ID, college, leader, member count, large
  high-contrast QR with quiet zone, entry instructions. Event name/date/
  venue come from `EVENT_NAME` / `EVENT_DATE` / `EVENT_VENUE` in `.env`.
- Frontend Teams page: **Generate QR pass** button per team; once active,
  shows the pass image with PNG/PDF download buttons.
- Not yet: Excel import, scanner, attendance, auth, dashboard. Entry
  status in lookup is `not_entered` for everyone until Milestone 6.

## Acceptance criteria
- [x] One active QR per team, enforced by the database
- [x] Token unpredictable, no personal data in QR payload
- [x] Regenerate returns the same pass, never a second active QR
- [x] Lookup returns team/leader/college/members/status, no phone/email
- [x] Invalid token rejected (404)
- [x] PNG + PDF pass downloads work
- [x] Backend pytest passes; frontend build succeeds
- [x] Verified on real PostgreSQL (migration + live API + duplicate block)
- [ ] Live run on the deployment Supabase after `alembic upgrade head`

## Known limitations
- No auth yet — lookup is open on local dev only; do not deploy publicly
  until Milestone 8. Anyone with a pass token can view that team's
  volunteer view (names only, no contacts).
- No revoke/reissue UI yet (Milestone 9); `revoked_at` column is ready.
- Pass distribution (email/WhatsApp) is Milestone 10; download manually
  for now.

## Suggested commit
`feat(milestone-3): one active QR pass per team with PNG/PDF download`

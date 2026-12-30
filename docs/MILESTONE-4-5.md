# Milestones 4+5 — Excel Import + Scanner (combined)

## Milestone 4 — Import
- Upload `.xlsx`/`.csv` (max 10 MB). Two sheet shapes, auto-detected or
  chosen manually:
  - **One row per team**: Registration ID, Team Name, College, Leader
    Name/Email/Phone, Member 2–4 Name/Email/Phone.
  - **One row per participant**: rows grouped by Registration ID, with an
    "Is Leader" yes/no column.
- Column mapping is suggested automatically from header names and can be
  corrected manually in the preview screen, then re-checked.
- **Preview before import**: valid teams listed, every problem shown with
  sheet row number (missing fields, duplicate registration ID in file or
  already in database, team size > 4, zero/two leaders, duplicate member
  name, invalid email, inconsistent team name/college across rows).
  Preview writes nothing.
- Commit imports only valid teams; problem teams are skipped and counted.
  The exact same file (SHA-256 hash in `import_history`, migration `0003`)
  cannot be imported twice — duplicate import returns 409.
- Import history screen/API: filename, teams/participants created, skipped.
- **Bulk QR**: "Generate QR for all teams" button (Import page + Teams
  page). Idempotent — teams with a pass keep the same QR.
- Blank import templates in `templates/` (headers only, no sample data).
- Distribution note: email/WhatsApp one-click sending to leaders after
  verification is a later milestone. Nothing is sent now; no mock sends
  either — bulk generate only creates passes.

## Milestone 5 — Scanner
- `/scanner` page, smartphone-first: rear camera via `html5-qrcode`,
  QR image upload fallback, manual token/payload paste fallback.
- Repeat scans of the same code are ignored until "Scan next".
- Valid pass: green card with team, registration ID, college, leader,
  members with entry status (no phone/email). Invalid: red card,
  "do not admit" guidance. Vibration feedback where supported.
- **No attendance confirmation yet** — that is Milestone 6. Scanning
  alone admits nobody; the screen says so.
- Camera needs HTTPS or localhost. On the laptop, localhost works; on a
  phone it will work after deployment with HTTPS (later milestone).
  Until then test with image upload / manual paste on phone, camera on
  laptop.

## APIs added
- `POST /api/import/preview` (multipart: file, sheet_format, mapping?)
- `POST /api/import/commit` (same; 409 duplicate file)
- `GET /api/import/history`
- `POST /api/import/bulk-qr`

## Acceptance criteria
- [x] Both sheet formats import correctly (xlsx + csv)
- [x] Suggested + manual column mapping
- [x] Preview shows valid teams and row-level errors, writes nothing
- [x] Duplicate file import blocked; existing registration IDs skipped
- [x] Team size 1–4 and exactly-one-leader enforced on import
- [x] Bulk QR generate idempotent for all teams
- [x] Scanner: camera, image upload, manual fallback, invalid state,
      repeat-scan guard, member/status display, no contacts shown
- [x] Backend pytest passes; frontend build succeeds
- [x] Verified on real PostgreSQL (migration 0003 + live import/bulk/lookup)
- [ ] Live run on the deployment Supabase after `alembic upgrade head`
- [ ] Camera scan of a real printed/screen pass on his laptop

## Known limitations
- No auth yet — import/scanner open on local dev only (Milestone 8).
- Attendance confirm, partial entry, duplicate-entry prevention: M6.
- Email/WhatsApp distribution: later milestone, after verification flow.
- Import is valid-teams-only; fix skipped rows in the sheet and re-import
  as a corrected file (changed file = new hash, allowed).

## Suggested commits
`feat(milestone-4): Excel/CSV import with preview, mapping, bulk QR`
`feat(milestone-5): smartphone QR scanner with lookup display`

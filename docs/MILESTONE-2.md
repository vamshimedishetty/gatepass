# Milestone 2 — Database and Team Management

## Built
- Supabase cloud PostgreSQL via `DATABASE_URL` in `backend/.env` (session pooler). FastAPI backend stays; no local PostgreSQL install needed.
- Tables: `teams` (id, unique registration_id, name, college, created_at) and `participants` (id, team_id FK, name, email, phone, is_leader, created_at). Participants are individual rows — no member1..member4 columns.
- Rules: team size 1–4 and exactly one leader enforced in Pydantic validation; database also enforces unique registration_id and a partial unique index allowing only one leader per team.
- Alembic migration `0001_teams_participants`.
- APIs: `POST /api/teams` (201), `GET /api/teams`, `GET /api/teams/{id}`. Duplicate registration ID returns 409; invalid size/leader returns 422 with clear messages.
- Frontend `/teams` screen: add-team form (add/remove members up to 4, leader radio) + saved teams list. Landing links to it.
- Not yet: QR, Excel import, scanner, auth, dashboard.

## Acceptance criteria
- [x] 1, 2, 3, 4 member teams create successfully
- [x] 5 members rejected; no leader rejected; two leaders rejected
- [x] Duplicate registration ID rejected (409)
- [x] List + detail return saved data (persistence)
- [x] Frontend build succeeds; backend pytest passes
- [ ] Live run against the deployment Supabase project after he pastes his session-pooler string into `backend/.env` and runs `alembic upgrade head`

## Known limitations
- No auth yet — local development with test data only, do not deploy publicly.
- Supabase free projects pause when inactive; keep active before the event and export a backup.
- Unit tests use a throwaway SQLite file; schema/migration target PostgreSQL. Live Postgres verification status is stated in the delivery report.
- Edit/delete teams and member changes come in a later milestone.

## Suggested commit
`feat(milestone-2): teams and participants with Supabase PostgreSQL`

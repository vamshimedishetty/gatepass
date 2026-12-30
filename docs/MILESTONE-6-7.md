# Milestones 6+7 — Attendance + Dashboard

## What was built

### Milestone 6 — Attendance
- `attendance_records` table (Alembic `0004`): one first-entry row per
  participant, team, QR pass used, volunteer name, UTC timestamp.
- `POST /api/attendance/confirm` {token, participant_ids, volunteer_name}:
  admits selected members only. Partial entry works — 3 of 4 now, the 4th
  later on the same QR. Already-entered members are reported, never
  re-admitted. Foreign member IDs → 422, invalid/revoked QR → 404.
- Duplicate protection in three layers: pre-check existing records,
  UNIQUE constraint on `participant_id` in the database, and rollback +
  retry on a simultaneous-confirm race. Two volunteers confirming the
  same member at the same moment admit them exactly once; both get a
  correct answer.
- QR lookup now returns real `entry_status`, `checked_in_at` (UTC),
  `checked_in_at_ist` (display), and who verified them. No phone/email.
- Scanner page: member checkboxes (entered members locked with entry
  time), volunteer name field (remembered on the device — placeholder
  until auth in Milestone 8), big Confirm Entry button, success/error
  states. Scanning alone still admits nobody; only Confirm records entry,
  and success is shown only after the backend confirms.

### Milestone 7 — Dashboard
- `GET /api/dashboard/stats`: total teams, total participants, QR passes
  generated, checked in, yet to arrive, partial teams, fully checked-in
  teams, teams not arrived, 10 most recent entries. All from real data.
- `GET /api/dashboard/teams?search=&status=all|not_arrived|partial|full`:
  team list with leader, entered count, pass status.
- `GET /api/attendance?search=`: attendance list, newest first, IST times.
- Dashboard page: stat cards, search + status filter, teams table,
  recent activity, attendance list, 15-second auto-refresh.

## Acceptance criteria
- [x] Partial entry: subset admitted, rest later on same QR
- [x] Duplicate confirm admits nobody twice (API + DB constraint)
- [x] Concurrent confirms: each member admitted exactly once overall
- [x] Lookup shows real entered/not-entered + IST time + volunteer
- [x] Dashboard numbers match database; search/filter work
- [x] 36 backend tests pass; frontend build succeeds
- [x] Verified live on real PostgreSQL (embedded PG): migration, partial,
      rescan, 4-way concurrent, stats, attendance list

## Known limitations
- Volunteer name is typed, not authenticated (Milestone 8 auth).
- No exit/re-entry, supervisor exceptions, or distribution yet (M9/M10).
- First-entry only: a member who leaves and returns is still just
  "entered" until exit/re-entry lands.
- Not yet run on the deployment Supabase — happens with `alembic upgrade head`.

## Suggested commits
- `feat(milestone-6): individual attendance with duplicate + concurrent protection`
- `feat(milestone-7): dashboard stats, team filter, attendance list`

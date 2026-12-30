# Milestone 9 — Advanced Entry Operations

Built and verified. No distribution/deploy yet (Milestone 10).

## Features
- Exit / re-entry per member from the scanner (tick entered members).
  Presence is inside / outside / not entered; first attendance stays
  unique in `attendance_records`, movements append to `entry_events`.
- Admin entry rules on Dashboard: re-entry on/off + optional IST time
  window (`event_config` singleton). Backend enforces both.
- Occupancy on Dashboard: currently inside/outside, exit/re-entry counts.
- Supervisor manual admission (admin + supervisor): search team/member,
  physical ID check, select members, reason required; duplicate entry
  still blocked; every admission written to the audit log.
- Admin team management: edit team, add/remove member (1–4 kept),
  replace leader, cancel registration (QR stops working) / reactivate,
  delete team.
- QR revoke and reissue: old pass invalid immediately (lookup 404).
- Audit log page + API (admin + supervisor) with search, plus
  exit/re-entry history. Logged: team create/edit/delete/cancel/
  reactivate, member add/remove/update, leader replace, QR
  generate/revoke/reissue, manual admission, movement, rule changes.

## Migration
Alembic `0006`: `teams.status/cancelled_at`, `entry_events`,
`event_config`, `audit_logs`. Run `alembic upgrade head` once.

## Tests
- Pytest 46 passed (40 old + 6 new: exit/re-entry/occupancy/history,
  re-entry toggle + IST window, manual admission RBAC/reason/audit/
  duplicate, team edit/members/leader/cancel/delete, QR revoke/reissue
  old invalid, settings/movement RBAC).
- Real PostgreSQL (embedded): alembic rc 0, health 0.9.0, enter 2 →
  exit 1 (inside 1) → re-entry (inside 2), stats correct, reissue old
  lookup 404 / new 200, audit actions recorded.
- Frontend build succeeded.

## Limitations
- Not yet run on the deployment Supabase — happens with `alembic upgrade head`.
- Team edit uses simple prompts; member email/phone edit via API only.
- No email/WhatsApp distribution or deployment yet (Milestone 10).

## Suggested commit
`feat(milestone-9): exit/re-entry, manual admission, team management, QR revoke/reissue, audit log`

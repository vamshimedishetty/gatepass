# Milestone 8 — Authentication & Permissions

## Built
- `users` table (Alembic 0005): username, display name, PBKDF2-HMAC-SHA256
  password hash (600k iterations, per-user salt), role
  admin/supervisor/volunteer, active flag.
- JWT (HS256, `AUTH_SECRET` in backend/.env, 12h default TTL) issued on
  `POST /api/auth/login`; `GET /api/auth/me`, `POST /api/auth/logout`
  (frontend deletes token).
- Backend RBAC on every API: teams/import/QR admin + users = admin only;
  dashboard/attendance list = admin + supervisor; QR lookup + attendance
  confirm = any logged-in role. No token = 401, wrong role = 403.
- Attendance identity comes from the logged-in user (`user_id` +
  display name); typed volunteer name is ignored.
- Frontend: login page, role-guarded routes, top bar with user/role +
  logout, admin Users page (create/deactivate/delete accounts; deletion is
  permanent, blocks self/last-active-admin, and preserves attendance/audit
  history anonymized as “Deleted user”), pass image/
  downloads fetched with auth header.
- First admin via `python scripts/create_admin.py` (hidden password
  prompt or ADMIN_* env vars). No hardcoded password anywhere.

## Acceptance
- [x] Wrong password / no token rejected (401)
- [x] Volunteer denied teams/dashboard/users (403), allowed lookup+confirm
- [x] Supervisor allowed dashboard, denied teams
- [x] Admin creates volunteer account; deactivated user cannot login
- [x] Attendance records logged-in volunteer identity

## Limitations
- JWT in localStorage; logout is client-side (token valid till expiry if
  copied). Keep TTL short, HTTPS in production (M10).
- No password reset/self-service yet; admin recreates, deactivates, or deletes.
- Not yet run on the deployment Supabase — happens with the alembic upgrade.

## Suggested commit
`feat(milestone-8): login, roles and protected APIs`

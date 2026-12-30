# Milestone 11 — Admin ↔ Volunteer Communication

No group chat (event-day noise). Three focused channels instead:

## Built
- **Announcements**: admin/supervisor post (normal or urgent) from the
  **Announcements** page (`/comms`). Every logged-in user sees unread ones
  as a banner on every page (red for urgent), polling every 15 seconds,
  with mark-read per user and unread count. Author auto-reads own post.
- **Help requests**: volunteer taps **Request help** on the Scanner page,
  picks a category (invalid QR, ID mismatch, crowd, technical, medical,
  other) and message; if a team is scanned it is attached automatically.
  Admin/supervisor see open alerts on the **Dashboard** and Announcements
  page (15s polling, open count badge) and resolve with a note.
  Volunteers can see their own requests via API (`/api/help-requests/mine`).
- **Team note**: admin sets a note per team on the Teams page
  (**Set team note**); volunteer sees it in red on QR lookup after scanning.
  Empty note clears it.
- Tables: `announcements`, `announcement_reads` (unique per user),
  `help_requests`, `teams.admin_note` — Alembic `0008`.
- Audit log: announcement post, help request, help resolve, team note.

## RBAC (backend enforced)
- Post announcement: admin + supervisor. Volunteer 403, no token 401.
- Read announcements / mark read / raise help: any logged-in role.
- List all help / resolve: admin + supervisor. Volunteer sees only own.
- Set team note: admin only.

## Acceptance criteria
1. Admin posts urgent announcement → volunteer banner shows it within 15s,
   mark read clears it, unread count drops to 0. ✅ tested
2. Volunteer raises help from scanner with scanned team attached →
   admin dashboard alert appears → resolve with note → alert clears. ✅ tested
3. Admin sets team note → volunteer scan shows note; clear removes it. ✅ tested
4. Volunteer cannot post announcements, list all help, resolve, or set notes. ✅ tested

## Tests
- Pytest 56 passed (53 old + 3 new comms: announcement RBAC/read flow,
  help flow/RBAC, team note admin-only + lookup display).
- Real PostgreSQL live: alembic `0008` upgrade, health 1.1.0, announcement
  unread 1 → read → 0, help open → admin alert → resolved, note on lookup,
  volunteer post 403.
- Frontend `npm run build` succeeded (chunk-size warning only).

## Limitations
- Polling (15s), not push notifications — no sound/vibration alert yet;
  banner appears on next poll while the page is open.
- No announcement edit/delete or expiry; old ones stay in the list.
- Help requests have no reply thread — supervisor resolves with a note or
  posts an announcement.
- Not yet run on the deployment Supabase — happens with `alembic upgrade head`.

Suggested commit: `feat(milestone-11): announcements, volunteer help alerts, team notes`

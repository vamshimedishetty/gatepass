# Milestone 13 — Food Coupons

Separate food QR per participant (entry QR stays one per team), auto-redeem
by meal time. No ticking at the food counter.

## How it works

1. Admin opens **Food** page and adds every meal session manually with
   its name and IST start/end window (for example Lunch Day 1, Dinner,
   Breakfast, then Lunch Day 2). There is no default-meals button.
   **Overlapping active meals are blocked** — at any moment only one meal
   can be open, so only that meal can be redeemed.
2. Each meal has an **Only entered members** toggle (default on): a member
   who has not checked in at the gate cannot redeem food.
3. Admin clicks *Generate food QR for all members*, then
   *Send food passes to all leaders*. Each leader gets one PDF with one
   page per member (plus member PNGs by email) and shares each pass with
   its member. Per-team food resend / WhatsApp / PDF is on the
   Distribution page. Email is mock by default (`MAIL_MODE=smtp` to send).
4. Volunteer opens **Scanner → Food mode** and scans the member's food QR.
   The system finds the meal open right now and redeems it instantly:
   - Green: "<Meal> redeemed", member/team, remaining meals list.
   - Red: already taken (with time), no meal open (with next meal),
     not entered yet, or invalid pass. Do not serve on red.
5. Supervisor/admin can **override** a red result from the scanner:
   pick the meal, type the reason (audit-logged). Duplicate redemption
   is still blocked even for overrides.
6. Dashboard shows per-meal redeemed/eligible/remaining counts and the
   currently open meal. Food page shows the same plus pass counts.

## Safety

- Food QR encodes `GATEPASS-FOOD:v1:<random token>` only — no personal
  data. Entry QR tokens are not valid food passes and vice versa.
- `UNIQUE(meal_session_id, participant_id)` in the database blocks
  duplicate redemption even when two volunteers scan simultaneously.
- Exactly one active food pass per participant (partial unique index).
- Roles: meal management + distribution = admin; scan/redeem = any role;
  override + food stats = admin/supervisor. Backend-enforced.
- Admin can delete a meal session (Food page Delete button, confirmed).
  A meal that already has redemptions cannot be deleted (409) so food
  history is preserved — deactivate it instead. Unredeemed/sample meals
  delete cleanly. No migration needed.
- Redeem, override, meal create/update/delete, bulk generate, sends and
  downloads are audit-logged. Deleting a user anonymizes their food
  redemption history (kept, labelled "Deleted user").

## Migration

Alembic `0009` adds `food_passes`, `meal_sessions`, `meal_redemptions`
and `pass_deliveries.kind` (entry/food, so food sends never overwrite
entry delivery status). Run `alembic upgrade head` after deploying —
on Render the start command already does this on every deploy.

## Tests

`backend/tests/test_food.py` (7 tests): manual meal creation + overlap block,
auto-redeem current meal + duplicate + remaining meals, not-entered
eligibility + toggle, no-session + supervisor override + audit,
4-thread concurrent redeem exactly once, RBAC + leader distribution
(mock email, WhatsApp link, team PDF, bulk ZIP, member PNG), meal
delete (admin only, redeemed meal blocked, audit-logged).

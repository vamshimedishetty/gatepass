# Milestone 12 — Interface Refresh (light cyberpunk)

UI-only refresh. No backend, API, database, or functionality changes;
no Alembic migration needed. Food coupons remain a later milestone.

## What changed
- Light theme with cyberpunk accents: light blueprint-grid background with
  soft cyan/magenta aurora corners, dark text (readable in sunlight at the
  gate), cyan + magenta neon borders/glows, monospace uppercase headings.
- React Bits style adapted in-house, no new dependency: `SpotlightCard`
  (cursor-following radial glow) on dashboard stat cards with gradient
  mono numbers; gradient brand text; neon gradient primary buttons
  (cyan → blue → magenta) with glow. Semantic green/red/amber unchanged.
- Navigation shell: left sidebar on desktop (brand, role-filtered links,
  user + role + logout at the bottom); phone gets a top brand bar and a
  bottom nav with large touch targets and active pill highlight.
- Scanner: neon frame with glow and an animated scan line around the
  camera view (respects prefers-reduced-motion); success card pop
  animation; big confirm/exit/re-entry targets unchanged.
- All pages consistent: cyber cards (cyan-tinted border + gradient corner
  tick), cyan focus glow on inputs, mono uppercase table headers, row
  hover tint.

## Verify
Frontend `npm run build` succeeds; backend pytest 56 passed (unchanged).
On the laptop: copy `.env` from the m11 folder, start backend + frontend
as before (no `alembic upgrade head` needed), login and check sidebar /
phone bottom nav, dashboard spotlight cards, scanner frame.

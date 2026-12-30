# Event rehearsal checklist (run 2–3 days before, at the venue if possible)

## Data
- [ ] Real registration Excel received; import preview shows 0 errors
      (or every error understood and fixed with organisers)
- [ ] Team count in dashboard matches organisers' count
- [ ] Distribution verify list: every leader has email + WhatsApp number
- [ ] Bulk QR generated; bulk ZIP downloaded and stored offline
- [ ] Backup taken (`python scripts/backup_db.py`) after final import

## Distribution
- [ ] Mock send run first; delivery history looks right
- [ ] One real test email to your own dummy team (SMTP mode), pass opens
- [ ] Bulk email sent only after organiser verification; failures resent
      or sent via WhatsApp link (attach PNG/PDF before sending)
- [ ] Leaders told: one QR per team, college IDs for all members

## People & access
- [ ] Admin, supervisor, volunteer accounts created; each person logged in
      once on their own phone
- [ ] Volunteers cannot open Teams/Dashboard/Distribution (spot-check)
- [ ] Supervisor knows manual admission + reason recording

## Gate simulation (use dummy teams, then delete/cancel them)
- [ ] Full team entry in under ~30 seconds per team
- [ ] Partial entry: 2 of 4 now, remaining 2 later on same QR
- [ ] Duplicate scan shows already-entered, admits nobody twice
- [ ] Invalid/old (reissued) QR shows red do-not-admit
- [ ] Exit + re-entry; occupancy counts move correctly
- [ ] Two volunteers scanning the same team at once: no double admission
- [ ] Phone camera works on the deployed HTTPS URL at the actual gate;
      mobile signal checked there, not just in the office
- [ ] Backend woken up (health URL opened) 15 min before gates

## Fallbacks
- [ ] Printed team list + bulk ZIP on a laptop at the gate
- [ ] Paper entry sheet ready if internet dies; entries back-filled via
      supervisor manual admission when it returns
- [ ] Spare charged phone / power bank for volunteers
- [ ] Supabase project confirmed not paused the day before

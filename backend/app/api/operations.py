from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload
from app.api.auth import admin_only, admin_supervisor, any_role
from app.database.session import get_db
from app.models.operations import AuditLog, EntryEvent, EventConfig
from app.models.team import Participant, Team
from app.models.user import User
from app.schemas.operations import (AuditItem, EntryRulesIn, EntryRulesOut,
    ManualAdmissionIn, ManualAdmissionOut, MovementHistoryItem, MovementIn, MovementOut)
from app.services.attendance import (ForeignParticipantError, attendance_by_participant,
    build_lookup, confirm_entry, get_pass_team, latest_movements, to_ist)
from app.services.audit import log

router = APIRouter(tags=["operations"])
IST = ZoneInfo("Asia/Kolkata")

def get_config(db):
    cfg = db.get(EventConfig, 1)
    if cfg is None:
        cfg = EventConfig(id=1, reentry_enabled=True)
        db.add(cfg); db.commit(); db.refresh(cfg)
    return cfg

@router.get("/api/settings/entry-rules", response_model=EntryRulesOut)
def read_rules(db: Session = Depends(get_db), _: User = Depends(any_role)):
    c = get_config(db)
    return EntryRulesOut(reentry_enabled=c.reentry_enabled,
                         reentry_start=c.reentry_start, reentry_end=c.reentry_end)

@router.put("/api/settings/entry-rules", response_model=EntryRulesOut)
def update_rules(payload: EntryRulesIn, db: Session = Depends(get_db),
                 user: User = Depends(admin_only)):
    if payload.reentry_start and payload.reentry_end and payload.reentry_start >= payload.reentry_end:
        raise HTTPException(422, "Re-entry start time must be before end time")
    c = get_config(db)
    c.reentry_enabled = payload.reentry_enabled
    c.reentry_start = payload.reentry_start
    c.reentry_end = payload.reentry_end
    c.updated_at = datetime.now(timezone.utc)
    log(db, user, "entry_rules.update", "event_config",
        f"reentry_enabled={c.reentry_enabled} window={c.reentry_start}-{c.reentry_end} IST")
    db.commit()
    return EntryRulesOut(reentry_enabled=c.reentry_enabled,
                         reentry_start=c.reentry_start, reentry_end=c.reentry_end)

@router.post("/api/movement", response_model=MovementOut)
def movement(payload: MovementIn, db: Session = Depends(get_db),
             user: User = Depends(any_role)):
    qr_pass, team = get_pass_team(db, payload.token)
    if qr_pass is None:
        raise HTTPException(404, "Invalid QR pass")
    by_id = {p.id: p for p in team.participants}
    if any(pid not in by_id for pid in payload.participant_ids):
        raise HTTPException(422, "Selected member does not belong to this team")
    if payload.action == "reentry":
        cfg = get_config(db)
        if not cfg.reentry_enabled:
            raise HTTPException(403, "Re-entry is disabled by the admin")
        now_ist = datetime.now(IST).time()
        if cfg.reentry_start and now_ist < cfg.reentry_start:
            raise HTTPException(403, f"Re-entry opens at {cfg.reentry_start.strftime('%I:%M %p')} IST")
        if cfg.reentry_end and now_ist > cfg.reentry_end:
            raise HTTPException(403, f"Re-entry closed at {cfg.reentry_end.strftime('%I:%M %p')} IST")
    entered = attendance_by_participant(db, payload.participant_ids)
    moves = latest_movements(db, payload.participant_ids)
    moved, skipped = [], []
    for pid in payload.participant_ids:
        presence = ("not_entered" if pid not in entered else
                    "outside" if moves.get(pid) and moves[pid].event_type == "exit" else "inside")
        eligible = (presence == "inside") if payload.action == "exit" else (presence == "outside")
        if not eligible:
            skipped.append(f"{by_id[pid].name} ({presence.replace('_',' ')})")
            continue
        db.add(EntryEvent(participant_id=pid, team_id=team.id,
                          event_type=payload.action, user_id=user.id,
                          volunteer_name=user.display_name))
        moved.append(by_id[pid].name)
    if moved:
        log(db, user, f"movement.{payload.action}", f"team:{team.registration_id}",
            ", ".join(moved))
    db.commit()
    return MovementOut(action=payload.action, moved=moved, skipped=skipped,
                       lookup=build_lookup(db, team))

@router.get("/api/movement/history", response_model=list[MovementHistoryItem])
def movement_history(search: str = "", limit: int = Query(200, le=1000),
                     db: Session = Depends(get_db), _: User = Depends(admin_supervisor)):
    stmt = (select(EntryEvent, Participant, Team)
            .join(Participant, Participant.id == EntryEvent.participant_id)
            .join(Team, Team.id == EntryEvent.team_id)
            .order_by(EntryEvent.created_at.desc(), EntryEvent.id.desc()).limit(limit))
    if search.strip():
        like = f"%{search.strip()}%"
        stmt = stmt.where(or_(Participant.name.ilike(like), Team.name.ilike(like),
                              Team.registration_id.ilike(like)))
    return [MovementHistoryItem(id=e.id, participant_name=p.name, team_name=t.name,
            registration_id=t.registration_id, event_type=e.event_type,
            volunteer_name=e.volunteer_name, created_at=e.created_at,
            created_at_ist=to_ist(e.created_at))
            for e, p, t in db.execute(stmt).all()]

@router.get("/api/manual-lookup")
def manual_lookup(search: str, db: Session = Depends(get_db),
                  _: User = Depends(admin_supervisor)):
    """Supervisor search when a team cannot show its QR. No contacts."""
    if len(search.strip()) < 2:
        raise HTTPException(422, "Type at least 2 characters to search")
    like = f"%{search.strip()}%"
    teams = db.scalars(select(Team).options(selectinload(Team.participants))
        .where(or_(Team.name.ilike(like), Team.registration_id.ilike(like),
                   Team.college.ilike(like),
                   Team.id.in_(select(Participant.team_id).where(Participant.name.ilike(like)))))
        .order_by(Team.id).limit(20)).all()
    return [build_lookup(db, t) for t in teams]

@router.post("/api/manual-admission", response_model=ManualAdmissionOut)
def manual_admission(payload: ManualAdmissionIn, db: Session = Depends(get_db),
                     user: User = Depends(admin_supervisor)):
    team = db.scalar(select(Team).options(selectinload(Team.participants))
                     .where(Team.id == payload.team_id))
    if team is None:
        raise HTTPException(404, "Team not found")
    if team.status == "cancelled":
        raise HTTPException(403, "This registration is cancelled")
    try:
        admitted, already = confirm_entry(db, _NoPass(), team,
            payload.participant_ids, user.display_name, user.id)
    except ForeignParticipantError as exc:
        raise HTTPException(422, str(exc))
    log(db, user, "manual_admission", f"team:{team.registration_id}",
        f"reason={payload.reason.strip()} admitted={[a.name for a in admitted]} "
        f"already={[a.name for a in already]}")
    db.commit()
    return ManualAdmissionOut(admitted=admitted, already_entered=already,
                              lookup=build_lookup(db, team))

class _NoPass:
    id = None

@router.get("/api/audit", response_model=list[AuditItem])
def audit(search: str = "", limit: int = Query(200, le=1000),
          db: Session = Depends(get_db), _: User = Depends(admin_supervisor)):
    stmt = select(AuditLog).order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(limit)
    if search.strip():
        like = f"%{search.strip()}%"
        stmt = stmt.where(or_(AuditLog.action.ilike(like), AuditLog.entity.ilike(like),
                              AuditLog.actor_name.ilike(like), AuditLog.details.ilike(like)))
    return [AuditItem(id=a.id, actor_name=a.actor_name, actor_role=a.actor_role,
            action=a.action, entity=a.entity, details=a.details,
            created_at=a.created_at, created_at_ist=to_ist(a.created_at))
            for a in db.scalars(stmt).all()]

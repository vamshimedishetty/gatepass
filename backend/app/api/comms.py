"""Admin <-> volunteer communication (Milestone 11).

Announcements: admin/supervisor post, every logged-in user reads (polling),
mark-read per user. Help requests: volunteer raises from scanner,
admin/supervisor see alerts and resolve. Team note: admin sets, shown on
QR lookup. No group chat by design — event-day noise stays low.
"""
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.api.auth import admin_only, admin_supervisor, any_role
from app.database.session import get_db
from app.models.comms import Announcement, AnnouncementRead, HelpRequest
from app.models.team import Team
from app.models.user import User
from app.schemas.comms import (AnnouncementIn, AnnouncementListOut,
    AnnouncementOut, HelpRequestIn, HelpRequestOut, ResolveIn, TeamNoteIn)
from app.services.attendance import to_ist
from app.services.audit import log

router = APIRouter(tags=["comms"])

def _ann_out(a: Announcement, read_ids: set[int]) -> AnnouncementOut:
    return AnnouncementOut(id=a.id, title=a.title, body=a.body, priority=a.priority,
        author_name=a.author_name, author_role=a.author_role,
        created_at=a.created_at, created_at_ist=to_ist(a.created_at),
        is_read=a.id in read_ids)

@router.post("/api/announcements", response_model=AnnouncementOut, status_code=201)
def post_announcement(payload: AnnouncementIn, db: Session = Depends(get_db),
                      user: User = Depends(admin_supervisor)):
    a = Announcement(title=payload.title, body=payload.body, priority=payload.priority,
        author_user_id=user.id, author_name=user.display_name, author_role=user.role)
    db.add(a); db.flush()
    # Author has obviously read their own announcement.
    db.add(AnnouncementRead(announcement_id=a.id, user_id=user.id))
    log(db, user, "announcement.post", f"announcement:{a.id}", f"[{a.priority}] {a.title}")
    db.commit(); db.refresh(a)
    return _ann_out(a, {a.id})

@router.get("/api/announcements", response_model=AnnouncementListOut)
def list_announcements(limit: int = Query(50, ge=1, le=200),
                       db: Session = Depends(get_db), user: User = Depends(any_role)):
    rows = db.scalars(select(Announcement).order_by(
        Announcement.created_at.desc(), Announcement.id.desc()).limit(limit)).all()
    read_ids = set(db.scalars(select(AnnouncementRead.announcement_id).where(
        AnnouncementRead.user_id == user.id)).all())
    total = db.scalar(select(func.count(Announcement.id))) or 0
    return AnnouncementListOut(
        announcements=[_ann_out(a, read_ids) for a in rows],
        unread_count=max(total - len(read_ids), 0))

@router.post("/api/announcements/{announcement_id}/read")
def mark_read(announcement_id: int, db: Session = Depends(get_db),
              user: User = Depends(any_role)):
    if db.get(Announcement, announcement_id) is None:
        raise HTTPException(404, "Announcement not found")
    if not db.scalar(select(AnnouncementRead).where(
            AnnouncementRead.announcement_id == announcement_id,
            AnnouncementRead.user_id == user.id)):
        db.add(AnnouncementRead(announcement_id=announcement_id, user_id=user.id))
        try:
            db.commit()
        except IntegrityError:  # double tap race: already read is fine
            db.rollback()
    return {"ok": True, "announcement_id": announcement_id, "is_read": True}

def _help_out(db: Session, h: HelpRequest) -> HelpRequestOut:
    team = db.get(Team, h.team_id) if h.team_id else None
    return HelpRequestOut(id=h.id, category=h.category, message=h.message,
        team_id=h.team_id, team_name=team.name if team else None,
        registration_id=team.registration_id if team else None,
        requester_name=h.requester_name, requester_role=h.requester_role,
        status=h.status, resolved_by_name=h.resolved_by_name,
        resolution_note=h.resolution_note, created_at=h.created_at,
        created_at_ist=to_ist(h.created_at), resolved_at=h.resolved_at,
        resolved_at_ist=to_ist(h.resolved_at) if h.resolved_at else None)

@router.post("/api/help-requests", response_model=HelpRequestOut, status_code=201)
def create_help(payload: HelpRequestIn, db: Session = Depends(get_db),
                user: User = Depends(any_role)):
    if payload.team_id is not None and db.get(Team, payload.team_id) is None:
        raise HTTPException(404, "Team not found")
    h = HelpRequest(category=payload.category, message=payload.message,
        team_id=payload.team_id, requester_user_id=user.id,
        requester_name=user.display_name, requester_role=user.role)
    db.add(h); db.flush()
    log(db, user, "help.request", f"help:{h.id}", f"[{h.category}] {h.message}")
    db.commit(); db.refresh(h)
    return _help_out(db, h)

@router.get("/api/help-requests", response_model=list[HelpRequestOut])
def list_help(status: str = Query("open", pattern="^(open|resolved|all)$"),
              db: Session = Depends(get_db), _: User = Depends(admin_supervisor)):
    q = select(HelpRequest).order_by(HelpRequest.created_at.desc(), HelpRequest.id.desc()).limit(100)
    if status != "all":
        q = q.where(HelpRequest.status == status)
    return [_help_out(db, h) for h in db.scalars(q).all()]

@router.get("/api/help-requests/mine", response_model=list[HelpRequestOut])
def my_help(db: Session = Depends(get_db), user: User = Depends(any_role)):
    rows = db.scalars(select(HelpRequest).where(
        HelpRequest.requester_user_id == user.id).order_by(
        HelpRequest.created_at.desc(), HelpRequest.id.desc()).limit(50)).all()
    return [_help_out(db, h) for h in rows]

@router.post("/api/help-requests/{help_id}/resolve", response_model=HelpRequestOut)
def resolve_help(help_id: int, payload: ResolveIn, db: Session = Depends(get_db),
                 user: User = Depends(admin_supervisor)):
    h = db.get(HelpRequest, help_id)
    if h is None:
        raise HTTPException(404, "Help request not found")
    if h.status != "resolved":
        h.status = "resolved"; h.resolved_by_user_id = user.id
        h.resolved_by_name = user.display_name
        h.resolution_note = payload.resolution_note.strip()
        h.resolved_at = datetime.now(timezone.utc)
        log(db, user, "help.resolve", f"help:{h.id}", h.resolution_note or "resolved")
        db.commit(); db.refresh(h)
    return _help_out(db, h)

@router.put("/api/teams/{team_id}/note")
def set_team_note(team_id: int, payload: TeamNoteIn, db: Session = Depends(get_db),
                  user: User = Depends(admin_only)):
    team = db.get(Team, team_id)
    if team is None:
        raise HTTPException(404, "Team not found")
    team.admin_note = payload.admin_note.strip()
    log(db, user, "team.note", f"team:{team.registration_id}",
        team.admin_note or "(note cleared)")
    db.commit()
    return {"ok": True, "team_id": team.id, "admin_note": team.admin_note}

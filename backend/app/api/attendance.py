from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.api.auth import admin_supervisor, any_role
from app.database.session import get_db
from app.models.user import User
from app.models.attendance import AttendanceRecord
from app.models.qr_pass import QrPass
from app.models.team import Participant, Team
from app.schemas.attendance import (
    AttendanceItem, ConfirmEntryIn, ConfirmEntryOut, DashboardStats,
    DashboardTeam,
)
from app.services.attendance import (
    ForeignParticipantError, build_lookup, confirm_entry, dashboard_stats,
    get_pass_team, to_ist,
)

router = APIRouter(tags=["attendance"])


@router.post("/api/attendance/confirm", response_model=ConfirmEntryOut)
def confirm(payload: ConfirmEntryIn, db: Session = Depends(get_db), user: User = Depends(any_role)):
    """Confirm entry for selected members. Scanning alone admits nobody;
    only this call records attendance, and never twice for one member."""
    qr_pass, team = get_pass_team(db, payload.token)
    if qr_pass is None:
        raise HTTPException(404, "Invalid QR pass")
    try:
        admitted, already = confirm_entry(
            db, qr_pass, team, payload.participant_ids, user.display_name, user.id
        )
    except ForeignParticipantError as exc:
        raise HTTPException(422, str(exc))
    lookup = build_lookup(db, team)
    return ConfirmEntryOut(
        team_id=team.id, registration_id=team.registration_id,
        team_name=team.name, admitted=admitted, already_entered=already,
        checked_in_count=lookup.checked_in_count,
        member_count=lookup.member_count, lookup=lookup,
    )


@router.get("/api/attendance", response_model=list[AttendanceItem])
def list_attendance(search: str = "", limit: int = Query(200, le=1000),
                    db: Session = Depends(get_db), _: User = Depends(admin_supervisor)):
    stmt = (
        select(AttendanceRecord, Participant, Team)
        .join(Participant, Participant.id == AttendanceRecord.participant_id)
        .join(Team, Team.id == AttendanceRecord.team_id)
        .order_by(AttendanceRecord.checked_in_at.desc(),
                  AttendanceRecord.id.desc())
        .limit(limit)
    )
    if search.strip():
        like = f"%{search.strip()}%"
        stmt = stmt.where(or_(
            Participant.name.ilike(like), Team.name.ilike(like),
            Team.registration_id.ilike(like),
            AttendanceRecord.volunteer_name.ilike(like),
        ))
    return [
        AttendanceItem(
            id=r.id, participant_id=p.id, participant_name=p.name,
            is_leader=p.is_leader, team_id=t.id, team_name=t.name,
            registration_id=t.registration_id, college=t.college,
            volunteer_name=r.volunteer_name, checked_in_at=r.checked_in_at,
            checked_in_at_ist=to_ist(r.checked_in_at),
        )
        for r, p, t in db.execute(stmt).all()
    ]


@router.get("/api/dashboard/stats", response_model=DashboardStats)
def stats(db: Session = Depends(get_db), _: User = Depends(admin_supervisor)):
    return dashboard_stats(db)


@router.get("/api/dashboard/teams", response_model=list[DashboardTeam])
def dashboard_teams(search: str = "", status: str = "all",
                    db: Session = Depends(get_db), _: User = Depends(admin_supervisor)):
    if status not in ("all", "not_arrived", "partial", "full"):
        raise HTTPException(422, "status must be all, not_arrived, partial or full")
    stmt = (
        select(Team)
        .options(selectinload(Team.participants), selectinload(Team.qr_passes))
        .order_by(Team.id)
    )
    if search.strip():
        like = f"%{search.strip()}%"
        stmt = stmt.where(or_(
            Team.name.ilike(like), Team.registration_id.ilike(like),
            Team.college.ilike(like),
        ))
    teams = db.scalars(stmt).all()
    entered_ids = set(db.scalars(select(AttendanceRecord.participant_id)).all())
    out = []
    for t in teams:
        member_ids = [p.id for p in t.participants]
        entered = sum(1 for pid in member_ids if pid in entered_ids)
        team_status = ("full" if member_ids and entered == len(member_ids)
                       else "partial" if entered else "not_arrived")
        if status != "all" and team_status != status:
            continue
        leader = next((p for p in t.participants if p.is_leader), None)
        out.append(DashboardTeam(
            id=t.id, registration_id=t.registration_id, name=t.name,
            college=t.college, leader_name=leader.name if leader else None,
            member_count=len(member_ids), checked_in_count=entered,
            status=team_status, pass_generated=t.qr_pass is not None,
        ))
    return out

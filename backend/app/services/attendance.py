"""Attendance confirmation + dashboard data (Milestones 6+7).

Duplicate safety is layered:
1. We check existing records first and only insert new members.
2. attendance_records.participant_id is UNIQUE in the database, so a
   simultaneous confirm of the same member cannot create a second row.
3. If that constraint fires (a race), we roll back, re-read who is now
   entered, and retry once with only the still-missing members. Both
   volunteers get a correct answer; nobody is admitted twice.
"""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.models.attendance import AttendanceRecord
from app.models.operations import EntryEvent
from app.models.qr_pass import QrPass
from app.models.team import Participant, Team
from app.schemas.attendance import AdmittedMember
from app.schemas.qr_pass import LookupMember, QrLookupOut
from app.services.qr_pass import parse_qr_payload

IST = ZoneInfo("Asia/Kolkata")


def to_ist(dt: datetime) -> str:
    if dt.tzinfo is None:  # SQLite returns naive; stored values are UTC
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(IST).strftime("%d %b %Y, %I:%M %p IST")


def get_pass_team(db: Session, raw_token: str):
    qr_pass = db.scalar(
        select(QrPass)
        .options(selectinload(QrPass.team).selectinload(Team.participants))
        .where(QrPass.token == parse_qr_payload(raw_token))
    )
    if qr_pass is None or not qr_pass.is_active or qr_pass.team.status == "cancelled":
        return None, None
    return qr_pass, qr_pass.team


def attendance_by_participant(db: Session, participant_ids: list[int]):
    if not participant_ids:
        return {}
    rows = db.scalars(
        select(AttendanceRecord).where(
            AttendanceRecord.participant_id.in_(participant_ids)
        )
    ).all()
    return {r.participant_id: r for r in rows}


def latest_movements(db: Session, participant_ids: list[int]):
    if not participant_ids: return {}
    rows=db.scalars(select(EntryEvent).where(EntryEvent.participant_id.in_(participant_ids))
        .order_by(EntryEvent.created_at,EntryEvent.id)).all()
    out={}
    for r in rows: out[r.participant_id]=r
    return out

def build_lookup(db: Session, team: Team) -> QrLookupOut:
    records = attendance_by_participant(db, [p.id for p in team.participants])
    moves = latest_movements(db, [p.id for p in team.participants])
    leader = next((p for p in team.participants if p.is_leader), None)
    members=[]; inside=0
    for p in team.participants:
        rec=records.get(p.id); mv=moves.get(p.id)
        presence="not_entered" if not rec else ("outside" if mv and mv.event_type=="exit" else "inside")
        if presence=="inside": inside+=1
        members.append(LookupMember(id=p.id,name=p.name,is_leader=p.is_leader,
            entry_status="entered" if rec else "not_entered",
            checked_in_at=rec.checked_in_at if rec else None,
            checked_in_at_ist=to_ist(rec.checked_in_at) if rec else None,
            volunteer_name=rec.volunteer_name if rec else None,
            presence=presence,
            last_movement_ist=to_ist(mv.created_at) if mv else None))
    return QrLookupOut(team_id=team.id,registration_id=team.registration_id,
        team_name=team.name,college=team.college,
        leader_name=leader.name if leader else None,
        member_count=len(team.participants),checked_in_count=len(records),
        pass_status="active",team_status=team.status,inside_count=inside,admin_note=getattr(team,'admin_note','') or '',members=members)

def _admitted(p: Participant, rec: AttendanceRecord) -> AdmittedMember:
    return AdmittedMember(
        id=p.id, name=p.name, is_leader=p.is_leader,
        checked_in_at=rec.checked_in_at,
        checked_in_at_ist=to_ist(rec.checked_in_at),
        volunteer_name=rec.volunteer_name,
    )


class ForeignParticipantError(ValueError):
    pass


def confirm_entry(db: Session, qr_pass: QrPass, team: Team,
                  participant_ids: list[int], volunteer_name: str, user_id: int | None = None):
    """Admit selected members once. Returns (admitted, already_entered)."""
    by_id = {p.id: p for p in team.participants}
    foreign = [pid for pid in participant_ids if pid not in by_id]
    if foreign:
        raise ForeignParticipantError(
            "Selected member does not belong to this team"
        )

    admitted: list[AdmittedMember] = []
    for _attempt in range(3):
        existing = attendance_by_participant(db, participant_ids)
        missing = [pid for pid in participant_ids if pid not in existing]
        if not missing:
            already = [_admitted(by_id[pid], existing[pid])
                       for pid in participant_ids]
            return admitted, already
        now = datetime.now(timezone.utc)
        records = [
            AttendanceRecord(
                participant_id=pid, team_id=team.id, qr_pass_id=qr_pass.id,
                volunteer_name=volunteer_name, user_id=user_id, checked_in_at=now,
            )
            for pid in missing
        ]
        db.add_all(records)
        try:
            db.commit()
        except IntegrityError:
            # Another volunteer confirmed someone in the same moment.
            db.rollback()
            continue
        for rec in records:
            db.refresh(rec)
            admitted.append(_admitted(by_id[rec.participant_id], rec))
        existing = attendance_by_participant(db, participant_ids)
        already = [
            _admitted(by_id[pid], existing[pid])
            for pid in participant_ids
            if pid in existing and all(a.id != pid for a in admitted)
        ]
        return admitted, already
    # Extremely contended: report current truth rather than erroring.
    existing = attendance_by_participant(db, participant_ids)
    already = [_admitted(by_id[pid], existing[pid])
               for pid in participant_ids if pid in existing]
    return admitted, already


def dashboard_stats(db: Session) -> dict:
    total_teams = db.scalar(select(func.count(Team.id))) or 0
    total_participants = db.scalar(select(func.count(Participant.id))) or 0
    passes = db.scalar(
        select(func.count(QrPass.id)).where(QrPass.is_active.is_(True))
    ) or 0
    checked_in = db.scalar(select(func.count(AttendanceRecord.id))) or 0

    per_team = db.execute(
        select(Team.id, func.count(Participant.id),
               func.count(AttendanceRecord.id))
        .outerjoin(Participant, Participant.team_id == Team.id)
        .outerjoin(AttendanceRecord,
                   AttendanceRecord.participant_id == Participant.id)
        .group_by(Team.id)
    ).all()
    partial = sum(1 for _id, members, entered in per_team
                  if 0 < entered < members)
    full = sum(1 for _id, members, entered in per_team
               if members and entered == members)
    not_arrived = sum(1 for _id, _m, entered in per_team if entered == 0)

    recent_rows = db.execute(
        select(AttendanceRecord, Participant, Team)
        .join(Participant, Participant.id == AttendanceRecord.participant_id)
        .join(Team, Team.id == AttendanceRecord.team_id)
        .order_by(AttendanceRecord.checked_in_at.desc(),
                  AttendanceRecord.id.desc())
        .limit(10)
    ).all()
    recent = [
        {
            "participant_name": p.name, "team_name": t.name,
            "registration_id": t.registration_id,
            "volunteer_name": r.volunteer_name,
            "checked_in_at": r.checked_in_at,
            "checked_in_at_ist": to_ist(r.checked_in_at),
        }
        for r, p, t in recent_rows
    ]
    entered_ids=list(db.scalars(select(AttendanceRecord.participant_id)).all())
    moves=latest_movements(db,entered_ids)
    outside=sum(1 for pid in entered_ids if moves.get(pid) and moves[pid].event_type=="exit")
    exit_count=db.scalar(select(func.count(EntryEvent.id)).where(EntryEvent.event_type=="exit")) or 0
    reentry_count=db.scalar(select(func.count(EntryEvent.id)).where(EntryEvent.event_type=="reentry")) or 0
    return {
        "currently_inside": checked_in-outside, "currently_outside": outside,
        "exit_count": exit_count, "reentry_count": reentry_count,
        "total_teams": total_teams,
        "total_participants": total_participants,
        "passes_generated": passes,
        "checked_in": checked_in,
        "yet_to_arrive": total_participants - checked_in,
        "partial_teams": partial,
        "fully_checked_in_teams": full,
        "not_arrived_teams": not_arrived,
        "recent_activity": recent,
    }

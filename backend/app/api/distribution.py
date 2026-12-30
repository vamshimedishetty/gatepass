"""Distribution endpoints (Milestone 10), admin only.

Verify list -> bulk generate -> one-click email (mock by default) /
manual WhatsApp links -> delivery tracking + resend -> bulk ZIP.
"""
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.auth import admin_only
from app.core import config
from app.database.session import get_db
from app.models.distribution import PassDelivery
from app.models.team import Team
from app.models.user import User
from app.schemas.distribution import DeliveryOut, SendIn, SendOut, VerifyOut, WhatsAppOut
from app.services import distribution as dist
from app.services.audit import log
from app.services.qr_pass import get_or_create_active_pass

router = APIRouter(prefix="/api/distribution", tags=["distribution"])

def _team_or_404(db: Session, team_id: int) -> Team:
    team = db.scalar(select(Team).options(selectinload(Team.participants),
                     selectinload(Team.qr_passes)).where(Team.id == team_id))
    if team is None:
        raise HTTPException(404, "Team not found")
    return team

@router.get("/verify", response_model=VerifyOut)
def verify(db: Session = Depends(get_db), _: User = Depends(admin_only)):
    rows = dist.verify_rows(db)
    return {"mail_mode": config.MAIL_MODE, "total_teams": len(rows),
            "ready_email": sum(r["ready_email"] for r in rows),
            "ready_whatsapp": sum(r["ready_whatsapp"] for r in rows),
            "missing_pass": sum(not r["has_qr_pass"] and r["team_status"] == "active" for r in rows),
            "rows": rows}

@router.post("/bulk-generate")
def bulk_generate(db: Session = Depends(get_db), user: User = Depends(admin_only)):
    created = existing = 0
    for team in dist.active_teams(db):
        _, was_created = get_or_create_active_pass(db, team)
        created += was_created; existing += not was_created
    log(db, user, "distribution.bulk_generate", "all-teams",
        f"created={created} existing={existing}"); db.commit()
    return {"total_teams": created + existing, "created": created, "already_existing": existing}

def _send(db, teams, user) -> dict:
    rows = [dist.send_email_to_team(db, t, user) for t in teams]
    log(db, user, "distribution.send_email", "all-teams" if len(teams) != 1 else f"team:{teams[0].registration_id}",
        f"mode={config.MAIL_MODE} attempted={len(rows)} "
        f"sent={sum(r['status']=='sent' for r in rows)} mock={sum(r['status']=='mock_sent' for r in rows)} "
        f"failed={sum(r['status']=='failed' for r in rows)} skipped={sum(r['status']=='skipped' for r in rows)}")
    db.commit()
    return {"mail_mode": config.MAIL_MODE, "attempted": len(rows),
            "sent": sum(r["status"] == "sent" for r in rows),
            "mock_sent": sum(r["status"] == "mock_sent" for r in rows),
            "failed": sum(r["status"] == "failed" for r in rows),
            "skipped": sum(r["status"] == "skipped" for r in rows), "rows": rows}

@router.post("/send-email", response_model=SendOut)
def send_email(payload: SendIn, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    """One click: email every selected (default all active) team's leader."""
    return _send(db, dist.active_teams(db, payload.team_ids), user)

@router.post("/teams/{team_id}/resend-email", response_model=SendOut)
def resend_email(team_id: int, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    team = _team_or_404(db, team_id)
    if team.status == "cancelled":
        raise HTTPException(403, "This registration is cancelled")
    return _send(db, [team], user)

@router.post("/teams/{team_id}/whatsapp-link", response_model=WhatsAppOut)
def whatsapp_link(team_id: int, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    team = _team_or_404(db, team_id)
    if team.status == "cancelled":
        raise HTTPException(403, "This registration is cancelled")
    result = dist.whatsapp_link(team)
    if result is None:
        raise HTTPException(422, "Leader WhatsApp number missing or invalid")
    phone, message, link = result
    qr_pass, _ = get_or_create_active_pass(db, team)
    dist._record(db, team, qr_pass, "whatsapp", phone, "link_opened", user)
    log(db, user, "distribution.whatsapp_link", f"team:{team.registration_id}", "wa.me link opened")
    db.commit()
    return {"team_id": team.id, "registration_id": team.registration_id,
            "phone": phone, "message": message, "wa_link": link, "status": "link_opened"}

@router.get("/deliveries", response_model=list[DeliveryOut])
def deliveries(limit: int = 100, db: Session = Depends(get_db), _: User = Depends(admin_only)):
    rows = db.execute(
        select(PassDelivery, Team.registration_id).join(Team, Team.id == PassDelivery.team_id)
        .order_by(PassDelivery.id.desc()).limit(min(limit, 500))).all()
    return [{"id": r.id, "team_id": r.team_id, "registration_id": reg, "channel": r.channel,
             "recipient": r.recipient, "status": r.status, "attempts": r.attempts,
             "last_error": r.last_error, "actor_name": r.actor_name,
             "created_at": r.created_at, "sent_at": r.sent_at} for r, reg in rows]

@router.get("/bulk-download.zip")
def bulk_download(db: Session = Depends(get_db), user: User = Depends(admin_only)):
    data = dist.bulk_zip(db)
    log(db, user, "distribution.bulk_download", "all-teams", f"zip bytes={len(data)}"); db.commit()
    return Response(content=data, media_type="application/zip",
                    headers={"Content-Disposition": 'attachment; filename="all-entry-passes.zip"'})

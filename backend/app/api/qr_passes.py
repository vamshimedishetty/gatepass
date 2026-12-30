from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database.session import get_db
from app.models.qr_pass import QrPass
from app.models.team import Team
from app.schemas.qr_pass import QrLookupOut, QrPassOut
from app.services.attendance import build_lookup, get_pass_team
from datetime import datetime, timezone
from app.api.auth import admin_only, any_role
from app.models.user import User
from app.services.audit import log
from app.services.qr_pass import new_token
from app.services.qr_pass import (
    get_active_pass,
    get_or_create_active_pass,
    parse_qr_payload,
    render_pass_pdf,
    render_pass_png,
)

router = APIRouter(tags=["qr-passes"])


def _get_team_or_404(db: Session, team_id: int) -> Team:
    team = db.scalar(
        select(Team)
        .options(selectinload(Team.participants))
        .where(Team.id == team_id)
    )
    if team is None:
        raise HTTPException(404, "Team not found")
    return team


@router.post(
    "/api/teams/{team_id}/qr-pass", response_model=QrPassOut, status_code=201
)
def generate_qr_pass(team_id: int, response: Response, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    """Generate the team's QR pass. Calling again returns the same pass."""
    team = _get_team_or_404(db, team_id)
    if team.status == "cancelled":
        raise HTTPException(403, "This registration is cancelled")
    qr_pass, created = get_or_create_active_pass(db, team)
    if created:
        log(db, user, "qr.generate", f"team:{team.registration_id}", "pass generated"); db.commit()
    if not created:
        response.status_code = 200
    return qr_pass


@router.get("/api/teams/{team_id}/qr-pass", response_model=QrPassOut)
def get_qr_pass(team_id: int, db: Session = Depends(get_db), _=Depends(admin_only)):
    _get_team_or_404(db, team_id)
    qr_pass = get_active_pass(db, team_id)
    if qr_pass is None:
        raise HTTPException(404, "QR pass not generated yet")
    return qr_pass


@router.get("/api/teams/{team_id}/qr-pass.png")
def download_qr_pass_png(team_id: int, db: Session = Depends(get_db), _=Depends(admin_only)):
    team = _get_team_or_404(db, team_id)
    qr_pass, _ = get_or_create_active_pass(db, team)
    return Response(
        content=render_pass_png(team, qr_pass),
        media_type="image/png",
        headers={
            "Content-Disposition": f'inline; filename="{team.registration_id}-entry-pass.png"'
        },
    )


@router.get("/api/teams/{team_id}/qr-pass.pdf")
def download_qr_pass_pdf(team_id: int, db: Session = Depends(get_db), _=Depends(admin_only)):
    team = _get_team_or_404(db, team_id)
    qr_pass, _ = get_or_create_active_pass(db, team)
    return Response(
        content=render_pass_pdf(team, qr_pass),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{team.registration_id}-entry-pass.pdf"'
        },
    )


@router.get("/api/qr-lookup/{token}", response_model=QrLookupOut)
def qr_lookup(token: str, db: Session = Depends(get_db), _=Depends(any_role)):
    """Volunteer view after scanning: team + members + real entry status,
    no phone/email. Scanning alone admits nobody."""
    qr_pass, team = get_pass_team(db, token)
    if qr_pass is None:
        raise HTTPException(404, "Invalid QR pass")
    return build_lookup(db, team)


@router.post("/api/teams/{team_id}/qr-pass/revoke")
def revoke_qr_pass(team_id: int, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    team = _get_team_or_404(db, team_id)
    qr_pass = get_active_pass(db, team_id)
    if qr_pass is None:
        raise HTTPException(404, "No active QR pass to revoke")
    qr_pass.is_active = False
    qr_pass.revoked_at = datetime.now(timezone.utc)
    log(db, user, "qr.revoke", f"team:{team.registration_id}", "old QR invalid from now")
    db.commit()
    return {"ok": True, "revoked": True}

@router.post("/api/teams/{team_id}/qr-pass/reissue", response_model=QrPassOut, status_code=201)
def reissue_qr_pass(team_id: int, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    team = _get_team_or_404(db, team_id)
    if team.status == "cancelled":
        raise HTTPException(403, "This registration is cancelled")
    old = get_active_pass(db, team_id)
    if old is not None:
        old.is_active = False
        old.revoked_at = datetime.now(timezone.utc)
        db.flush()
    qr_pass = QrPass(team_id=team.id, token=new_token(), is_active=True)
    db.add(qr_pass)
    log(db, user, "qr.reissue", f"team:{team.registration_id}", "new QR issued, old invalid")
    db.commit(); db.refresh(qr_pass)
    return qr_pass

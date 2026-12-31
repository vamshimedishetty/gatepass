"""Pass distribution (Milestone 10): email (mock default / SMTP), WhatsApp
manual wa.me links, delivery tracking, bulk ZIP of passes.

Safety: MAIL_MODE defaults to "mock" — sends are recorded as mock_sent and
nothing leaves the machine. Real sending needs MAIL_MODE=smtp plus SMTP_*
in backend/.env, set deliberately by the admin.
"""
import csv, io, re, smtplib, zipfile
from datetime import datetime, timezone
from email.message import EmailMessage
from urllib.parse import quote

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core import config
from app.models.distribution import PassDelivery
from app.models.qr_pass import QrPass
from app.models.team import Team
from app.services.qr_pass import get_or_create_active_pass, render_pass_pdf, render_pass_png

def leader(team: Team):
    return next((p for p in team.participants if p.is_leader), None)

def active_teams(db: Session, team_ids=None) -> list[Team]:
    q = (select(Team).options(selectinload(Team.participants), selectinload(Team.qr_passes))
         .where(Team.status == "active").order_by(Team.registration_id))
    if team_ids is not None:
        q = q.where(Team.id.in_(team_ids or [-1]))
    return list(db.scalars(q).all())

def normalize_phone(raw: str | None) -> str | None:
    """Digits only, country code included. Bare 10-digit Indian number -> 91 prefix."""
    if not raw:
        return None
    digits = re.sub(r"\D", "", raw)
    if digits.startswith("0"):
        digits = digits[1:]
    if len(digits) == 10:
        digits = "91" + digits
    return digits if 11 <= len(digits) <= 15 else None

def pass_message(team: Team) -> str:
    lead = leader(team)
    meta = " · ".join(x for x in [config.EVENT_DATE, config.EVENT_VENUE] if x)
    lines = [
        f"Hello {lead.name if lead else 'Team Leader'},",
        "",
        f"Your GatePass team entry pass for {config.EVENT_NAME} is ready.",
        f"Team: {team.name} ({team.registration_id})",
        f"College: {team.college}",
        f"Members: {len(team.participants)}",
    ]
    if meta:
        lines.append(meta)
    lines += ["", "Show the attached QR pass at the entry gate. "
              "All members must carry their college ID for verification.",
              "One QR works for the whole team, even if members arrive at different times.",
              "", "— GatePass"]
    return "\n".join(lines)

def whatsapp_link(team: Team) -> tuple[str, str, str] | None:
    lead = leader(team)
    phone = normalize_phone(lead.phone if lead else None)
    if not phone:
        return None
    msg = pass_message(team) + "\n\n(Attach the QR pass PNG/PDF downloaded from the admin panel before sending.)"
    return phone, msg, f"https://wa.me/{phone}?text={quote(msg)}"

def _record(db, team, qr_pass, channel, recipient, status, user, error="", kind="entry"):
    now = datetime.now(timezone.utc)
    row = PassDelivery(team_id=team.id, qr_pass_id=qr_pass.id if qr_pass else None,
                       channel=channel, kind=kind, recipient=recipient or "", status=status,
                       last_error=error[:2000],
                       actor_user_id=getattr(user, "id", None),
                       actor_name=getattr(user, "display_name", "system"),
                       sent_at=now if status in ("sent", "mock_sent", "link_opened") else None)
    db.add(row)
    return row

def _build_email(team: Team, qr_pass: QrPass) -> EmailMessage:
    lead = leader(team)
    msg = EmailMessage()
    msg["Subject"] = f"GatePass — {config.EVENT_NAME} Team Entry Pass ({team.registration_id})"
    msg["From"] = config.SMTP_FROM or config.SMTP_USERNAME
    msg["To"] = lead.email
    msg.set_content(pass_message(team))
    msg.add_attachment(render_pass_png(team, qr_pass), maintype="image", subtype="png",
                       filename=f"{team.registration_id}-entry-pass.png")
    msg.add_attachment(render_pass_pdf(team, qr_pass), maintype="application", subtype="pdf",
                       filename=f"{team.registration_id}-entry-pass.pdf")
    return msg

def _smtp_send(msg: EmailMessage) -> None:
    if not (config.SMTP_HOST and config.SMTP_USERNAME and config.SMTP_PASSWORD):
        raise RuntimeError("SMTP not configured: set SMTP_HOST, SMTP_USERNAME, SMTP_PASSWORD in backend/.env")
    with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=30) as s:
        if config.SMTP_USE_TLS:
            s.starttls()
        s.login(config.SMTP_USERNAME, config.SMTP_PASSWORD)
        s.send_message(msg)

def send_email_to_team(db: Session, team: Team, user) -> dict:
    """Generate pass if needed, then mock-send or SMTP-send to the leader."""
    lead = leader(team)
    qr_pass, _ = get_or_create_active_pass(db, team)
    if not lead or not lead.email:
        _record(db, team, qr_pass, "email", "", "skipped", user, "Leader email missing")
        db.commit()
        return {"team_id": team.id, "registration_id": team.registration_id,
                "recipient": "", "status": "skipped", "error": "Leader email missing"}
    try:
        if config.MAIL_MODE == "smtp":
            _smtp_send(_build_email(team, qr_pass))
            status = "sent"
        else:
            _build_email(team, qr_pass)  # prove attachments render; send nothing
            status = "mock_sent"
        _record(db, team, qr_pass, "email", lead.email, status, user)
        db.commit()
        return {"team_id": team.id, "registration_id": team.registration_id,
                "recipient": lead.email, "status": status, "error": ""}
    except Exception as exc:  # SMTP/render failure recorded, never crashes the batch
        db.rollback()
        _record(db, team, qr_pass, "email", lead.email, "failed", user, str(exc))
        db.commit()
        return {"team_id": team.id, "registration_id": team.registration_id,
                "recipient": lead.email, "status": "failed", "error": str(exc)[:300]}

def latest_status(db: Session) -> dict[tuple[int, str], PassDelivery]:
    rows = db.scalars(select(PassDelivery).order_by(PassDelivery.id)).all()
    return {(r.team_id, r.channel, getattr(r, "kind", "entry")): r for r in rows}  # later rows win

def verify_rows(db: Session) -> list[dict]:
    latest = latest_status(db)
    out = []
    teams = list(db.scalars(
        select(Team).options(selectinload(Team.participants), selectinload(Team.qr_passes))
        .order_by(Team.registration_id)).all())
    for team in teams:
        lead = leader(team)
        issues = []
        if team.status == "cancelled":
            issues.append("Registration cancelled")
        if not lead:
            issues.append("No leader")
        elif not lead.email:
            issues.append("Leader email missing")
        if not lead or not normalize_phone(lead.phone):
            issues.append("Leader WhatsApp number missing/invalid")
        if team.qr_pass is None:
            issues.append("QR pass not generated yet")
        email_row = latest.get((team.id, "email", "entry"))
        wa_row = latest.get((team.id, "whatsapp", "entry"))
        last = max([r.sent_at for r in (email_row, wa_row) if r and r.sent_at], default=None)
        out.append({
            "team_id": team.id, "registration_id": team.registration_id,
            "team_name": team.name, "college": team.college,
            "leader_name": lead.name if lead else "-",
            "leader_email": lead.email if lead else None,
            "leader_phone": lead.phone if lead else None,
            "member_count": len(team.participants), "team_status": team.status,
            "has_qr_pass": team.qr_pass is not None,
            "ready_email": team.status == "active" and bool(lead and lead.email),
            "ready_whatsapp": team.status == "active" and bool(lead and normalize_phone(lead.phone)),
            "issues": issues,
            "email_status": email_row.status if email_row else None,
            "whatsapp_status": wa_row.status if wa_row else None,
            "last_sent_at": last,
        })
    return out

def bulk_zip(db: Session) -> bytes:
    """ZIP with PNG+PDF pass per active team plus a manifest CSV."""
    buf = io.BytesIO()
    manifest = io.StringIO()
    writer = csv.writer(manifest)
    writer.writerow(["registration_id", "team_name", "college", "leader", "leader_email", "members", "png", "pdf"])
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for team in active_teams(db):
            qr_pass, _ = get_or_create_active_pass(db, team)
            png_name = f"{team.registration_id}-entry-pass.png"
            pdf_name = f"{team.registration_id}-entry-pass.pdf"
            z.writestr(png_name, render_pass_png(team, qr_pass))
            z.writestr(pdf_name, render_pass_pdf(team, qr_pass))
            lead = leader(team)
            writer.writerow([team.registration_id, team.name, team.college,
                             lead.name if lead else "", lead.email if lead else "",
                             len(team.participants), png_name, pdf_name])
        z.writestr("manifest.csv", manifest.getvalue())
    return buf.getvalue()

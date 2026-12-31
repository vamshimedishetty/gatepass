"""Food coupons: separate food QR per participant, auto-redeem by time.

Volunteer scans a member food QR in Food mode -> system finds the one
meal session open right now (IST windows, overlaps forbidden) and
redeems it instantly. No ticking. Duplicate scan = red already-taken.
UNIQUE(meal, participant) blocks simultaneous scans at the database.
"""
import csv, io, secrets, smtplib, zipfile
from datetime import datetime, timezone
from email.message import EmailMessage
from urllib.parse import quote

import qrcode
from PIL import Image, ImageDraw
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core import config
from app.models.attendance import AttendanceRecord
from app.models.food import FoodPass, MealRedemption, MealSession
from app.models.team import Participant, Team
from app.services.attendance import to_ist
from app.services.distribution import _record, active_teams, leader, normalize_phone
from app.services.qr_pass import _font

FOOD_PREFIX = "GATEPASS-FOOD:v1:"
def aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)

def parse_food_payload(raw: str) -> str:
    raw = raw.strip()
    return raw[len(FOOD_PREFIX):] if raw.startswith(FOOD_PREFIX) else raw

def food_payload(token: str) -> str:
    return FOOD_PREFIX + token

# ---------- food passes ----------
def get_active_food_pass(db: Session, participant_id: int) -> FoodPass | None:
    return db.scalar(select(FoodPass).where(
        FoodPass.participant_id == participant_id, FoodPass.is_active.is_(True)))

def get_or_create_food_pass(db: Session, participant: Participant) -> tuple[FoodPass, bool]:
    existing = get_active_food_pass(db, participant.id)
    if existing is not None:
        return existing, False
    fp = FoodPass(participant_id=participant.id, team_id=participant.team_id,
                  token=secrets.token_urlsafe(32), is_active=True)
    db.add(fp)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        winner = get_active_food_pass(db, participant.id)
        if winner is None:
            raise
        return winner, False
    db.refresh(fp)
    return fp, True

def bulk_generate_food_passes(db: Session) -> dict:
    created = existing = 0
    for team in active_teams(db):
        for p in team.participants:
            _, was = get_or_create_food_pass(db, p)
            created += was; existing += not was
    return {"total_participants": created + existing, "created": created,
            "already_existing": existing}

def _food_qr_image(token: str, box_size: int = 12) -> Image.Image:
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M,
                       box_size=box_size, border=4)
    qr.add_data(food_payload(token)); qr.make(fit=True)
    return qr.make_image(fill_color="black", back_color="white").convert("RGB")

def render_food_png(team: Team, participant: Participant, fp: FoodPass) -> bytes:
    width, height = 900, 1250
    img = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(img)
    orange, dark, grey = (234, 88, 12), (15, 23, 42), (100, 116, 139)
    draw.rectangle([0, 0, width, 150], fill=orange)
    draw.text((width/2, 58), config.EVENT_NAME, font=_font(44, True), fill="white", anchor="mm")
    draw.text((width/2, 112), "GatePass · Food Pass", font=_font(30), fill="white", anchor="mm")
    draw.text((width/2, 205), participant.name, font=_font(46, True), fill=dark, anchor="mm")
    draw.text((width/2, 263), f"{team.name} · {team.registration_id}", font=_font(30), fill=grey, anchor="mm")
    draw.text((width/2, 313), team.college, font=_font(30), fill=grey, anchor="mm")
    qr_img = _food_qr_image(fp.token, box_size=14)
    img.paste(qr_img, ((width - qr_img.width)//2, 380))
    y = 380 + qr_img.width + 45
    draw.text((width/2, y), "Show this QR at the food counter.", font=_font(30, True), fill=dark, anchor="mm")
    draw.text((width/2, y+46), "One scan per meal. Do not share this pass.", font=_font(28), fill=grey, anchor="mm")
    buf = io.BytesIO(); img.save(buf, format="PNG"); return buf.getvalue()

def render_team_food_pdf(db: Session, team: Team) -> bytes:
    """One PDF for the leader: one page per member food pass."""
    buf = io.BytesIO(); page_w, page_h = A4
    c = canvas.Canvas(buf, pagesize=A4)
    c.setTitle(f"GatePass - {config.EVENT_NAME} Food Passes - {team.registration_id}")
    for p in team.participants:
        fp, _ = get_or_create_food_pass(db, p)
        c.setFillColorRGB(234/255, 88/255, 12/255); c.rect(0, page_h-110, page_w, 110, stroke=0, fill=1)
        c.setFillColorRGB(1, 1, 1); c.setFont("Helvetica-Bold", 26)
        c.drawCentredString(page_w/2, page_h-58, config.EVENT_NAME)
        c.setFont("Helvetica", 15); c.drawCentredString(page_w/2, page_h-86, "GatePass · Food Pass")
        c.setFillColorRGB(15/255, 23/255, 42/255); c.setFont("Helvetica-Bold", 24)
        c.drawCentredString(page_w/2, page_h-165, p.name)
        c.setFillColorRGB(100/255, 116/255, 139/255); c.setFont("Helvetica", 14)
        c.drawCentredString(page_w/2, page_h-192, f"{team.name} · {team.registration_id} · {team.college}")
        qr_buf = io.BytesIO(); _food_qr_image(fp.token, 16).save(qr_buf, format="PNG"); qr_buf.seek(0)
        c.drawImage(ImageReader(qr_buf), (page_w-340)/2, page_h-216-340-30,
                    width=340, height=340, preserveAspectRatio=True, mask="auto")
        c.setFillColorRGB(15/255, 23/255, 42/255); c.setFont("Helvetica-Bold", 14)
        c.drawCentredString(page_w/2, page_h-216-340-70, "Show this QR at the food counter. One scan per meal.")
        c.showPage()
    c.save(); return buf.getvalue()

# ---------- meal sessions ----------
def meal_status(meal: MealSession, now: datetime) -> str:
    if not meal.is_active: return "inactive"
    if now < aware(meal.starts_at): return "upcoming"
    if now <= aware(meal.ends_at): return "open"
    return "closed"

def eligible_count(db: Session, meal: MealSession) -> int:
    if meal.only_entered:
        return db.scalar(select(func.count()).select_from(AttendanceRecord)
                         .join(Team, Team.id == AttendanceRecord.team_id)
                         .where(Team.status == "active")) or 0
    return db.scalar(select(func.count()).select_from(Participant)
                     .join(Team, Team.id == Participant.team_id)
                     .where(Team.status == "active")) or 0

def meal_out(db: Session, meal: MealSession, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    redeemed = db.scalar(select(func.count()).select_from(MealRedemption)
                         .where(MealRedemption.meal_session_id == meal.id)) or 0
    eligible = eligible_count(db, meal)
    return {"id": meal.id, "name": meal.name, "starts_at": aware(meal.starts_at),
            "ends_at": aware(meal.ends_at), "starts_at_ist": to_ist(meal.starts_at),
            "ends_at_ist": to_ist(meal.ends_at), "only_entered": meal.only_entered,
            "is_active": meal.is_active, "status": meal_status(meal, now),
            "redeemed_count": redeemed, "eligible_count": eligible,
            "remaining_count": max(eligible - redeemed, 0)}

def list_meals(db: Session) -> list[MealSession]:
    return list(db.scalars(select(MealSession).order_by(MealSession.starts_at)).all())

def find_overlap(db: Session, starts: datetime, ends: datetime,
                 exclude_id: int | None = None) -> MealSession | None:
    q = select(MealSession).where(MealSession.is_active.is_(True),
                                  MealSession.starts_at < ends,
                                  MealSession.ends_at > starts)
    if exclude_id: q = q.where(MealSession.id != exclude_id)
    return db.scalar(q)

def create_meal(db: Session, name, starts, ends, only_entered, user) -> MealSession:
    starts, ends = aware(starts), aware(ends)
    clash = find_overlap(db, starts, ends)
    if clash:
        raise ValueError(f"Overlaps with '{clash.name}' ({to_ist(clash.starts_at)} – "
                         f"{to_ist(clash.ends_at)}). Only one meal can be open at a time.")
    meal = MealSession(name=name.strip(), starts_at=starts, ends_at=ends,
                       only_entered=only_entered, is_active=True,
                       created_by_user_id=getattr(user, "id", None))
    db.add(meal); db.commit(); db.refresh(meal); return meal

def current_meal(db: Session, now: datetime) -> MealSession | None:
    return db.scalar(select(MealSession).where(
        MealSession.is_active.is_(True), MealSession.starts_at <= now,
        MealSession.ends_at >= now).order_by(MealSession.starts_at))

# ---------- redeem ----------
def _slots(db: Session, participant_id: int, now: datetime) -> list[dict]:
    reds = {r.meal_session_id: r for r in db.scalars(select(MealRedemption).where(
        MealRedemption.participant_id == participant_id)).all()}
    out = []
    for m in list_meals(db):
        if not m.is_active: continue
        r = reds.get(m.id)
        out.append({"meal_id": m.id, "name": m.name, "status": meal_status(m, now),
                    "redeemed": r is not None,
                    "redeemed_at_ist": to_ist(r.redeemed_at) if r else None})
    return out

def _result(db, status, message, fp=None, meal=None, redemption=None, now=None):
    now = now or datetime.now(timezone.utc)
    p = fp.participant if fp else None
    t = fp.team if fp else None
    slots = _slots(db, p.id, now) if p else []
    return {"status": status, "message": message,
            "meal_id": meal.id if meal else None,
            "meal_name": meal.name if meal else None,
            "participant_id": p.id if p else None,
            "participant_name": p.name if p else None,
            "is_leader": bool(p and p.is_leader),
            "team_id": t.id if t else None, "team_name": t.name if t else None,
            "registration_id": t.registration_id if t else None,
            "college": t.college if t else None,
            "redeemed_at_ist": to_ist(redemption.redeemed_at) if redemption else None,
            "volunteer_name": redemption.volunteer_name if redemption else None,
            "is_override": bool(redemption and redemption.is_override),
            "meals": slots,
            "remaining_meals": [s["name"] for s in slots if not s["redeemed"]]}

def _find_pass(db: Session, raw_token: str) -> FoodPass | None:
    return db.scalar(select(FoodPass)
        .options(selectinload(FoodPass.participant), selectinload(FoodPass.team))
        .where(FoodPass.token == parse_food_payload(raw_token)))

def _do_redeem(db, fp, meal, user, now, override=False, reason=""):
    existing = db.scalar(select(MealRedemption).where(
        MealRedemption.meal_session_id == meal.id,
        MealRedemption.participant_id == fp.participant_id))
    if existing:
        return _result(db, "already_redeemed",
                       f"{meal.name} already taken at {to_ist(existing.redeemed_at)}",
                       fp, meal, existing, now)
    row = MealRedemption(meal_session_id=meal.id, participant_id=fp.participant_id,
                         team_id=fp.team_id, food_pass_id=fp.id,
                         volunteer_name=user.display_name, user_id=user.id,
                         is_override=override, override_reason=reason, redeemed_at=now)
    db.add(row)
    try:
        db.commit()
    except IntegrityError:  # simultaneous scan won the race
        db.rollback()
        winner = db.scalar(select(MealRedemption).where(
            MealRedemption.meal_session_id == meal.id,
            MealRedemption.participant_id == fp.participant_id))
        return _result(db, "already_redeemed",
                       f"{meal.name} already taken at {to_ist(winner.redeemed_at)}",
                       fp, meal, winner, now)
    db.refresh(row)
    return _result(db, "redeemed", f"{meal.name} redeemed", fp, meal, row, now)

def redeem(db: Session, raw_token: str, user, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    fp = _find_pass(db, raw_token)
    if fp is None or not fp.is_active or fp.team.status == "cancelled":
        return _result(db, "invalid", "Invalid food pass. Do not serve.", now=now)
    meal = current_meal(db, now)
    if meal is None:
        nxt = db.scalar(select(MealSession).where(MealSession.is_active.is_(True),
                        MealSession.starts_at > now).order_by(MealSession.starts_at))
        msg = "No meal session is open right now."
        if nxt: msg += f" Next: {nxt.name} at {to_ist(nxt.starts_at)}."
        return _result(db, "no_session", msg, fp, None, None, now)
    if meal.only_entered and not db.scalar(select(AttendanceRecord).where(
            AttendanceRecord.participant_id == fp.participant_id)):
        return _result(db, "not_eligible",
                       f"{fp.participant.name} has not entered the venue yet. "
                       "Entry is required before food.", fp, meal, None, now)
    return _do_redeem(db, fp, meal, user, now)

def override_redeem(db: Session, raw_token: str, meal_id: int, reason: str,
                    user, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    fp = _find_pass(db, raw_token)
    if fp is None or not fp.is_active or fp.team.status == "cancelled":
        return _result(db, "invalid", "Invalid food pass. Do not serve.", now=now)
    meal = db.get(MealSession, meal_id)
    if meal is None:
        return _result(db, "invalid", "Meal session not found.", fp, None, None, now)
    return _do_redeem(db, fp, meal, user, now, override=True, reason=reason.strip())

# ---------- distribution to leader ----------
def food_message(team: Team) -> str:
    lead = leader(team)
    names = ", ".join(p.name for p in team.participants)
    return "\n".join([
        f"Hello {lead.name if lead else 'Team Leader'},", "",
        f"Food passes for your team at {config.EVENT_NAME} are ready.",
        f"Team: {team.name} ({team.registration_id})",
        f"Members: {names}", "",
        "The attached PDF has one food QR pass per member. Please share each "
        "pass with its member. At the food counter the QR is scanned once per "
        "scheduled meal session.",
        "", "— GatePass"])

def _build_food_email(db: Session, team: Team) -> EmailMessage:
    lead = leader(team)
    msg = EmailMessage()
    msg["Subject"] = f"GatePass — {config.EVENT_NAME} Food Passes ({team.registration_id})"
    msg["From"] = config.SMTP_FROM or config.SMTP_USERNAME
    msg["To"] = lead.email
    msg.set_content(food_message(team))
    msg.add_attachment(render_team_food_pdf(db, team), maintype="application",
                       subtype="pdf", filename=f"{team.registration_id}-food-passes.pdf")
    for p in team.participants:
        fp, _ = get_or_create_food_pass(db, p)
        msg.add_attachment(render_food_png(team, p, fp), maintype="image", subtype="png",
                           filename=f"{team.registration_id}-{p.name}-food-pass.png")
    return msg

def send_food_email_to_team(db: Session, team: Team, user) -> dict:
    lead = leader(team)
    if not lead or not lead.email:
        _record(db, team, None, "email", "", "skipped", user, "Leader email missing", kind="food")
        db.commit()
        return {"team_id": team.id, "registration_id": team.registration_id,
                "recipient": "", "status": "skipped", "error": "Leader email missing"}
    try:
        msg = _build_food_email(db, team)
        if config.MAIL_MODE == "smtp":
            if not (config.SMTP_HOST and config.SMTP_USERNAME and config.SMTP_PASSWORD):
                raise RuntimeError("SMTP not configured")
            with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=30) as s:
                if config.SMTP_USE_TLS: s.starttls()
                s.login(config.SMTP_USERNAME, config.SMTP_PASSWORD)
                s.send_message(msg)
            status = "sent"
        else:
            status = "mock_sent"
        _record(db, team, None, "email", lead.email, status, user, kind="food")
        db.commit()
        return {"team_id": team.id, "registration_id": team.registration_id,
                "recipient": lead.email, "status": status, "error": ""}
    except Exception as exc:
        db.rollback()
        _record(db, team, None, "email", lead.email, "failed", user, str(exc), kind="food")
        db.commit()
        return {"team_id": team.id, "registration_id": team.registration_id,
                "recipient": lead.email, "status": "failed", "error": str(exc)[:300]}

def food_whatsapp_link(team: Team):
    lead = leader(team)
    phone = normalize_phone(lead.phone if lead else None)
    if not phone: return None
    msg = food_message(team) + "\n\n(Attach the food passes PDF downloaded from the admin panel before sending.)"
    return phone, msg, f"https://wa.me/{phone}?text={quote(msg)}"

def bulk_food_zip(db: Session) -> bytes:
    buf = io.BytesIO(); manifest = io.StringIO(); writer = csv.writer(manifest)
    writer.writerow(["registration_id", "team_name", "college", "leader", "leader_email", "members", "food_pdf"])
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for team in active_teams(db):
            pdf_name = f"{team.registration_id}-food-passes.pdf"
            z.writestr(pdf_name, render_team_food_pdf(db, team))
            lead = leader(team)
            writer.writerow([team.registration_id, team.name, team.college,
                             lead.name if lead else "", lead.email if lead else "",
                             len(team.participants), pdf_name])
        z.writestr("manifest.csv", manifest.getvalue())
    return buf.getvalue()

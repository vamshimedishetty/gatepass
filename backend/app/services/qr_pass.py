"""QR pass generation and rendering (Milestone 3).

New QR payloads are `GATEPASS:v1:<token>` — an unpredictable random token
only. Legacy `HACKENTRY:v1:` passes remain readable so already-issued
passes keep working; the stored token is unchanged. No team or personal data is inside the QR; the backend looks the
team up by token after a scan.
"""
import io
import secrets

import qrcode
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import EVENT_DATE, EVENT_NAME, EVENT_VENUE
from app.models.qr_pass import QrPass
from app.models.team import Team

QR_PREFIX = "GATEPASS:v1:"
LEGACY_QR_PREFIXES = ("HACKENTRY:v1:",)


def new_token() -> str:
    return secrets.token_urlsafe(32)


def qr_payload(token: str) -> str:
    return QR_PREFIX + token


def parse_qr_payload(raw: str) -> str:
    """Accept either the full QR payload or a bare token."""
    raw = raw.strip()
    for prefix in (QR_PREFIX, *LEGACY_QR_PREFIXES):
        if raw.startswith(prefix):
            return raw[len(prefix):]
    return raw


def get_active_pass(db: Session, team_id: int) -> QrPass | None:
    return db.scalar(
        select(QrPass).where(QrPass.team_id == team_id, QrPass.is_active.is_(True))
    )


def get_or_create_active_pass(db: Session, team: Team) -> tuple[QrPass, bool]:
    """Return the team's active pass, creating it only if none exists.

    Regenerating never creates a second active pass. If two requests race,
    the database partial unique index rejects one insert and we return the
    winner's pass.
    """
    existing = get_active_pass(db, team.id)
    if existing is not None:
        return existing, False
    qr_pass = QrPass(team_id=team.id, token=new_token(), is_active=True)
    db.add(qr_pass)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        winner = get_active_pass(db, team.id)
        if winner is None:  # token collision is practically impossible; re-raise
            raise
        return winner, False
    db.refresh(qr_pass)
    return qr_pass, True


def _qr_image(token: str, box_size: int = 12) -> Image.Image:
    qr = qrcode.QRCode(
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=box_size,
        border=4,  # quiet zone scanners need around the code
    )
    qr.add_data(qr_payload(token))
    qr.make(fit=True)
    return qr.make_image(fill_color="black", back_color="white").convert("RGB")


def _font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    candidates = (
        ["DejaVuSans-Bold.ttf", "Arial Bold.ttf", "arialbd.ttf"]
        if bold
        else ["DejaVuSans.ttf", "Arial.ttf", "arial.ttf"]
    )
    for name in candidates:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _leader_name(team: Team) -> str:
    leader = next((p for p in team.participants if p.is_leader), None)
    return leader.name if leader else "-"


def render_pass_png(team: Team, qr_pass: QrPass) -> bytes:
    """Mobile-friendly pass image: event, team details, big QR, instructions."""
    width, height = 900, 1250
    img = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(img)
    blue, dark, grey = (37, 99, 235), (15, 23, 42), (100, 116, 139)

    draw.rectangle([0, 0, width, 150], fill=blue)
    draw.text((width / 2, 58), EVENT_NAME, font=_font(44, bold=True),
              fill="white", anchor="mm")
    draw.text((width / 2, 112), "GatePass · Team Entry Pass", font=_font(30),
              fill="white", anchor="mm")

    y = 205
    draw.text((width / 2, y), team.name, font=_font(46, bold=True),
              fill=dark, anchor="mm")
    y += 58
    draw.text((width / 2, y), f"{team.registration_id}  ·  {team.college}",
              font=_font(30), fill=grey, anchor="mm")
    y += 50
    draw.text(
        (width / 2, y),
        f"Leader: {_leader_name(team)}  ·  Members: {len(team.participants)}",
        font=_font(30), fill=grey, anchor="mm",
    )

    # Keep exact module size (no rescaling) so scanners read it cleanly.
    qr_img = _qr_image(qr_pass.token, box_size=14)
    qr_size = qr_img.width
    img.paste(qr_img, ((width - qr_size) // 2, 400))

    y = 400 + qr_size + 45
    meta = "  ·  ".join(x for x in [EVENT_DATE, EVENT_VENUE] if x)
    if meta:
        draw.text((width / 2, y), meta, font=_font(28), fill=grey, anchor="mm")
        y += 48
    draw.text((width / 2, y), "Show this QR at the entry gate.",
              font=_font(30, bold=True), fill=dark, anchor="mm")
    y += 46
    draw.text((width / 2, y), "Carry your college ID for verification.",
              font=_font(28), fill=grey, anchor="mm")

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def render_pass_pdf(team: Team, qr_pass: QrPass) -> bytes:
    """Printable A4 pass with the same details and a high-contrast QR."""
    buf = io.BytesIO()
    page_w, page_h = A4
    c = canvas.Canvas(buf, pagesize=A4)
    c.setTitle(f"GatePass - {EVENT_NAME} Entry Pass - {team.registration_id}")

    c.setFillColorRGB(37 / 255, 99 / 255, 235 / 255)
    c.rect(0, page_h - 110, page_w, 110, stroke=0, fill=1)
    c.setFillColorRGB(1, 1, 1)
    c.setFont("Helvetica-Bold", 26)
    c.drawCentredString(page_w / 2, page_h - 58, EVENT_NAME)
    c.setFont("Helvetica", 15)
    c.drawCentredString(page_w / 2, page_h - 86, "GatePass · Team Entry Pass")

    c.setFillColorRGB(15 / 255, 23 / 255, 42 / 255)
    c.setFont("Helvetica-Bold", 24)
    c.drawCentredString(page_w / 2, page_h - 165, team.name)
    c.setFillColorRGB(100 / 255, 116 / 255, 139 / 255)
    c.setFont("Helvetica", 14)
    c.drawCentredString(
        page_w / 2, page_h - 192, f"{team.registration_id}  ·  {team.college}"
    )
    c.drawCentredString(
        page_w / 2,
        page_h - 216,
        f"Leader: {_leader_name(team)}  ·  Members: {len(team.participants)}",
    )

    qr_buf = io.BytesIO()
    _qr_image(qr_pass.token, box_size=16).save(qr_buf, format="PNG")
    qr_buf.seek(0)
    qr_size = 340
    c.drawImage(
        ImageReader(qr_buf),
        (page_w - qr_size) / 2,
        page_h - 216 - qr_size - 30,
        width=qr_size,
        height=qr_size,
        preserveAspectRatio=True,
        mask="auto",
    )

    y = page_h - 216 - qr_size - 70
    meta = "  ·  ".join(x for x in [EVENT_DATE, EVENT_VENUE] if x)
    if meta:
        c.setFont("Helvetica", 13)
        c.drawCentredString(page_w / 2, y, meta)
        y -= 28
    c.setFillColorRGB(15 / 255, 23 / 255, 42 / 255)
    c.setFont("Helvetica-Bold", 15)
    c.drawCentredString(page_w / 2, y, "Show this QR at the entry gate.")
    c.setFillColorRGB(100 / 255, 116 / 255, 139 / 255)
    c.setFont("Helvetica", 13)
    c.drawCentredString(page_w / 2, y - 24, "Carry your college ID for verification.")

    c.showPage()
    c.save()
    return buf.getvalue()

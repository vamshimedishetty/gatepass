"""Food coupon endpoints: meal sessions, member food passes, auto-redeem
scanner, supervisor override, leader distribution. Admin manages meals
and distribution; any logged-in role scans/redeems; override is
admin+supervisor with a recorded reason."""
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.api.auth import admin_only, admin_supervisor, any_role
from app.core import config
from app.database.session import get_db
from app.models.food import FoodPass, MealRedemption, MealSession
from app.models.team import Participant, Team
from app.models.user import User
from app.schemas.food import (FoodStats, MealCreateIn, MealOut, MealUpdateIn,
                              OverrideIn, RedeemIn, RedeemOut, SendFoodIn)
from app.services import food as food_svc
from app.services.audit import log
from app.services.distribution import _record, active_teams

router = APIRouter(prefix="/api/food", tags=["food"])

def _team_or_404(db, team_id):
    team = db.scalar(select(Team).options(selectinload(Team.participants))
                     .where(Team.id == team_id))
    if team is None: raise HTTPException(404, "Team not found")
    return team

# ---------- meals ----------
@router.get("/meals", response_model=list[MealOut])
def list_meals(db: Session = Depends(get_db), _: User = Depends(any_role)):
    return [food_svc.meal_out(db, m) for m in food_svc.list_meals(db)]

@router.post("/meals", response_model=MealOut, status_code=201)
def create_meal(payload: MealCreateIn, db: Session = Depends(get_db),
                user: User = Depends(admin_only)):
    try:
        meal = food_svc.create_meal(db, payload.name, payload.starts_at,
                                    payload.ends_at, payload.only_entered, user)
    except ValueError as e:
        raise HTTPException(422, str(e))
    log(db, user, "food.meal_create", f"meal:{meal.name}",
        f"{food_svc.to_ist(meal.starts_at)} – {food_svc.to_ist(meal.ends_at)} only_entered={meal.only_entered}")
    db.commit()
    return food_svc.meal_out(db, meal)

@router.patch("/meals/{meal_id}", response_model=MealOut)
def update_meal(meal_id: int, payload: MealUpdateIn, db: Session = Depends(get_db),
                user: User = Depends(admin_only)):
    meal = db.get(MealSession, meal_id)
    if meal is None: raise HTTPException(404, "Meal session not found")
    starts = food_svc.aware(payload.starts_at) if payload.starts_at else food_svc.aware(meal.starts_at)
    ends = food_svc.aware(payload.ends_at) if payload.ends_at else food_svc.aware(meal.ends_at)
    if ends <= starts: raise HTTPException(422, "Meal end time must be after start time")
    is_active = meal.is_active if payload.is_active is None else payload.is_active
    if is_active:
        clash = food_svc.find_overlap(db, starts, ends, exclude_id=meal.id)
        if clash:
            raise HTTPException(422, f"Overlaps with '{clash.name}'. Only one meal can be open at a time.")
    if payload.name: meal.name = payload.name.strip()
    meal.starts_at, meal.ends_at, meal.is_active = starts, ends, is_active
    if payload.only_entered is not None: meal.only_entered = payload.only_entered
    log(db, user, "food.meal_update", f"meal:{meal.name}",
        f"window={food_svc.to_ist(starts)} – {food_svc.to_ist(ends)} active={is_active} only_entered={meal.only_entered}")
    db.commit(); db.refresh(meal)
    return food_svc.meal_out(db, meal)

@router.delete("/meals/{meal_id}")
def delete_meal(meal_id: int, db: Session = Depends(get_db),
                user: User = Depends(admin_only)):
    """Delete a meal session (admin only). A meal that already has
    redemptions is never deleted — that history must survive; the admin
    deactivates it instead. Unredeemed/sample meals delete cleanly."""
    meal = db.scalar(select(MealSession).where(MealSession.id == meal_id)
                     .with_for_update())
    if meal is None: raise HTTPException(404, "Meal session not found")
    redeemed = db.scalar(select(func.count()).select_from(MealRedemption)
                         .where(MealRedemption.meal_session_id == meal.id)) or 0
    if redeemed:
        raise HTTPException(409, f"'{meal.name}' already has {redeemed} "
                            "redemption(s) and cannot be deleted, so the "
                            "food history stays intact. Untick Active to "
                            "deactivate it instead.")
    name = meal.name
    log(db, user, "food.meal_delete", f"meal:{name}",
        f"window={food_svc.to_ist(meal.starts_at)} – {food_svc.to_ist(meal.ends_at)} "
        f"active={meal.is_active} only_entered={meal.only_entered} redemptions=0")
    db.delete(meal)
    db.commit()
    return {"deleted": True, "meal_id": meal_id, "name": name}

# ---------- passes ----------
@router.post("/passes/bulk-generate")
def bulk_generate(db: Session = Depends(get_db), user: User = Depends(admin_only)):
    result = food_svc.bulk_generate_food_passes(db)
    log(db, user, "food.bulk_generate", "all-participants",
        f"created={result['created']} existing={result['already_existing']}")
    db.commit()
    return result

@router.get("/teams/{team_id}/passes")
def team_passes(team_id: int, db: Session = Depends(get_db), _: User = Depends(admin_only)):
    team = _team_or_404(db, team_id)
    rows = []
    for p in team.participants:
        fp = food_svc.get_active_food_pass(db, p.id)
        rows.append({"participant_id": p.id, "name": p.name, "is_leader": p.is_leader,
                     "has_food_pass": fp is not None})
    return {"team_id": team.id, "registration_id": team.registration_id,
            "team_name": team.name, "members": rows}

@router.get("/teams/{team_id}/food-passes.pdf")
def team_food_pdf(team_id: int, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    team = _team_or_404(db, team_id)
    data = food_svc.render_team_food_pdf(db, team)
    log(db, user, "food.pdf_download", f"team:{team.registration_id}", "member food passes PDF")
    db.commit()
    return Response(content=data, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{team.registration_id}-food-passes.pdf"'})

@router.get("/participants/{participant_id}/food-pass.png")
def member_food_png(participant_id: int, db: Session = Depends(get_db), _: User = Depends(admin_only)):
    p = db.scalar(select(Participant).options(selectinload(Participant.team))
                  .where(Participant.id == participant_id))
    if p is None: raise HTTPException(404, "Participant not found")
    fp, _ = food_svc.get_or_create_food_pass(db, p)
    return Response(content=food_svc.render_food_png(p.team, p, fp), media_type="image/png",
                    headers={"Content-Disposition": f'attachment; filename="{p.team.registration_id}-{p.name}-food-pass.png"'})

# ---------- redeem ----------
@router.post("/redeem", response_model=RedeemOut)
def redeem(payload: RedeemIn, db: Session = Depends(get_db), user: User = Depends(any_role)):
    """Scan = redeem current meal. No ticking."""
    result = food_svc.redeem(db, payload.token, user)
    if result["status"] == "redeemed":
        log(db, user, "food.redeem", f"team:{result['registration_id']}",
            f"{result['participant_name']} · {result['meal_name']}")
        db.commit()
    return result

@router.post("/override", response_model=RedeemOut)
def override(payload: OverrideIn, db: Session = Depends(get_db),
             user: User = Depends(admin_supervisor)):
    result = food_svc.override_redeem(db, payload.token, payload.meal_session_id,
                                      payload.reason, user)
    if result["status"] == "redeemed":
        log(db, user, "food.override", f"team:{result['registration_id']}",
            f"{result['participant_name']} · {result['meal_name']} · reason: {payload.reason.strip()}")
        db.commit()
    return result

@router.get("/stats", response_model=FoodStats)
def stats(db: Session = Depends(get_db), _: User = Depends(admin_supervisor)):
    now = datetime.now(timezone.utc)
    meals = [food_svc.meal_out(db, m, now) for m in food_svc.list_meals(db)]
    current = food_svc.current_meal(db, now)
    return {"meals": meals,
            "total_redeemed": sum(m["redeemed_count"] for m in meals),
            "open_meal": current.name if current else None,
            "food_passes_generated": db.scalar(select(func.count()).select_from(FoodPass)
                                               .where(FoodPass.is_active.is_(True))) or 0,
            "total_participants": db.scalar(select(func.count()).select_from(Participant)
                                            .join(Team, Team.id == Participant.team_id)
                                            .where(Team.status == "active")) or 0}

# ---------- distribution to leader ----------
@router.post("/distribution/send-email")
def send_food_email(payload: SendFoodIn, db: Session = Depends(get_db),
                    user: User = Depends(admin_only)):
    teams = active_teams(db, payload.team_ids)
    rows = [food_svc.send_food_email_to_team(db, t, user) for t in teams]
    log(db, user, "food.send_email", "all-teams",
        f"mode={config.MAIL_MODE} attempted={len(rows)} "
        f"sent={sum(r['status']=='sent' for r in rows)} mock={sum(r['status']=='mock_sent' for r in rows)} "
        f"failed={sum(r['status']=='failed' for r in rows)} skipped={sum(r['status']=='skipped' for r in rows)}")
    db.commit()
    return {"mail_mode": config.MAIL_MODE, "attempted": len(rows),
            "sent": sum(r["status"] == "sent" for r in rows),
            "mock_sent": sum(r["status"] == "mock_sent" for r in rows),
            "failed": sum(r["status"] == "failed" for r in rows),
            "skipped": sum(r["status"] == "skipped" for r in rows), "rows": rows}

@router.post("/distribution/teams/{team_id}/resend-email")
def resend_food_email(team_id: int, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    team = _team_or_404(db, team_id)
    if team.status == "cancelled": raise HTTPException(403, "This registration is cancelled")
    return send_food_email(SendFoodIn(team_ids=[team_id]), db, user)

@router.post("/distribution/teams/{team_id}/whatsapp-link")
def food_whatsapp(team_id: int, db: Session = Depends(get_db), user: User = Depends(admin_only)):
    team = _team_or_404(db, team_id)
    if team.status == "cancelled": raise HTTPException(403, "This registration is cancelled")
    result = food_svc.food_whatsapp_link(team)
    if result is None: raise HTTPException(422, "Leader WhatsApp number missing or invalid")
    phone, message, link = result
    food_svc.bulk_generate_food_passes(db)
    _record(db, team, None, "whatsapp", phone, "link_opened", user, kind="food")
    log(db, user, "food.whatsapp_link", f"team:{team.registration_id}", "wa.me food link opened")
    db.commit()
    return {"team_id": team.id, "registration_id": team.registration_id,
            "phone": phone, "message": message, "wa_link": link, "status": "link_opened"}

@router.get("/distribution/bulk-download.zip")
def bulk_food_download(db: Session = Depends(get_db), user: User = Depends(admin_only)):
    data = food_svc.bulk_food_zip(db)
    log(db, user, "food.bulk_download", "all-teams", f"zip bytes={len(data)}")
    db.commit()
    return Response(content=data, media_type="application/zip",
                    headers={"Content-Disposition": 'attachment; filename="all-food-passes.zip"'})

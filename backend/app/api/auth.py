from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import delete as sql_delete, select, update
from sqlalchemy.orm import Session
from app.core.security import create_token, decode_token, hash_password, verify_password
from app.database.session import get_db
from app.models.attendance import AttendanceRecord
from app.models.comms import Announcement, AnnouncementRead, HelpRequest
from app.models.distribution import PassDelivery
from app.models.food import MealRedemption, MealSession
from app.models.operations import AuditLog, EntryEvent
from app.models.user import User
from app.services.audit import log as audit_log
from app.schemas.auth import LoginIn, LoginOut, UserCreateIn, UserOut

router = APIRouter(prefix="/api/auth", tags=["auth"])
users_router = APIRouter(prefix="/api/users", tags=["users"])

def user_out(u: User) -> UserOut:
    return UserOut(id=u.id, username=u.username, display_name=u.display_name,
                   role=u.role, is_active=u.is_active)

def get_current_user(authorization: str | None = Header(default=None),
                     db: Session = Depends(get_db)) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Login required")
    data = decode_token(authorization.split(" ",1)[1].strip())
    if not data:
        raise HTTPException(401, "Session expired or invalid, login again")
    user = db.get(User, int(data["sub"]))
    if user is None or not user.is_active:
        raise HTTPException(401, "Account is inactive")
    return user

def require_roles(*roles):
    def dep(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(403, f"Your role ({user.role}) cannot do this")
        return user
    return dep

admin_only = require_roles("admin")
admin_supervisor = require_roles("admin","supervisor")
any_role = require_roles("admin","supervisor","volunteer")

@router.post("/login", response_model=LoginOut)
def login(payload: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.username == payload.username.strip()))
    if user is None or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(401, "Wrong username or password")
    return LoginOut(access_token=create_token(user), user=user_out(user))

@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user_out(user)

@router.post("/logout")
def logout(user: User = Depends(get_current_user)):
    # JWT is stateless: frontend deletes the token. Short TTL limits exposure.
    return {"ok": True}

@users_router.get("", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db), _: User = Depends(admin_only)):
    return [user_out(u) for u in db.scalars(select(User).order_by(User.id)).all()]

@users_router.post("", response_model=UserOut, status_code=201)
def create_user(payload: UserCreateIn, db: Session = Depends(get_db),
                _: User = Depends(admin_only)):
    if db.scalar(select(User).where(User.username == payload.username)):
        raise HTTPException(409, "Username already exists")
    user = User(username=payload.username, display_name=payload.display_name,
                password_hash=hash_password(payload.password), role=payload.role)
    db.add(user); db.commit(); db.refresh(user)
    return user_out(user)

@users_router.post("/{user_id}/deactivate", response_model=UserOut)
def deactivate(user_id: int, db: Session = Depends(get_db),
               admin: User = Depends(admin_only)):
    user = db.get(User, user_id)
    if user is None: raise HTTPException(404, "User not found")
    if user.id == admin.id: raise HTTPException(422, "You cannot deactivate yourself")
    user.is_active = False; db.commit(); db.refresh(user)
    return user_out(user)

@users_router.post("/{user_id}/activate", response_model=UserOut)
def activate(user_id: int, db: Session = Depends(get_db),
             _: User = Depends(admin_only)):
    user = db.get(User, user_id)
    if user is None: raise HTTPException(404, "User not found")
    user.is_active = True; db.commit(); db.refresh(user)
    return user_out(user)


@users_router.delete("/{user_id}")
def delete_user(user_id: int, db: Session = Depends(get_db),
                admin: User = Depends(admin_only)):
    """Permanently delete an account while preserving operational history.

    History rows stay for attendance/audit integrity, but their user link is
    nulled and denormalized identity labels are anonymized. Announcement
    read receipts are personal state, so they are removed with the account.
    """
    user = db.scalar(select(User).where(User.id == user_id).with_for_update())
    if user is None:
        raise HTTPException(404, "User not found")
    if user.id == admin.id:
        raise HTTPException(422, "You cannot delete yourself")
    if user.role == "admin" and user.is_active:
        # Lock active admins so two admins cannot delete each other at the
        # same moment and leave the system with no active administrator.
        active_admins = db.scalars(
            select(User).where(User.role == "admin", User.is_active.is_(True))
            .with_for_update()
        ).all()
        if len(active_admins) <= 1:
            raise HTTPException(422, "You cannot delete the last active admin")

    deleted_id, deleted_role = user.id, user.role
    label = "Deleted user"
    anonymize = [
        update(AttendanceRecord).where(AttendanceRecord.user_id == deleted_id)
        .values(user_id=None, volunteer_name=label),
        update(EntryEvent).where(EntryEvent.user_id == deleted_id)
        .values(user_id=None, volunteer_name=label),
        update(AuditLog).where(AuditLog.actor_user_id == deleted_id)
        .values(actor_user_id=None, actor_name=label),
        update(PassDelivery).where(PassDelivery.actor_user_id == deleted_id)
        .values(actor_user_id=None, actor_name=label),
        update(Announcement).where(Announcement.author_user_id == deleted_id)
        .values(author_user_id=None, author_name=label),
        update(HelpRequest).where(HelpRequest.requester_user_id == deleted_id)
        .values(requester_user_id=None, requester_name=label),
        update(HelpRequest).where(HelpRequest.resolved_by_user_id == deleted_id)
        .values(resolved_by_user_id=None, resolved_by_name=label),
        update(MealRedemption).where(MealRedemption.user_id == deleted_id)
        .values(user_id=None, volunteer_name=label),
        update(MealSession).where(MealSession.created_by_user_id == deleted_id)
        .values(created_by_user_id=None),
        sql_delete(AnnouncementRead).where(AnnouncementRead.user_id == deleted_id),
    ]
    for statement in anonymize:
        db.execute(statement)
    audit_log(db, admin, "user.delete", f"user:{deleted_id}",
              f"Deleted {deleted_role} account; history preserved and anonymized")
    db.delete(user)
    db.commit()
    return {"ok": True, "deleted_user_id": deleted_id}

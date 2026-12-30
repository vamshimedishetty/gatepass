from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload
from app.database.session import get_db
from app.models.team import Participant, Team
from app.models.user import User
from app.schemas.team import (LeaderIn, ParticipantCreate, ParticipantUpdate,
    TeamCreate, TeamOut, TeamUpdate)
from app.api.auth import admin_only
from app.services.audit import log
router=APIRouter(prefix="/api/teams",tags=["teams"],dependencies=[Depends(admin_only)])

def _team(db,team_id):
    t=db.scalar(select(Team).options(selectinload(Team.participants),selectinload(Team.qr_passes)).where(Team.id==team_id))
    if not t: raise HTTPException(404,"Team not found")
    return t

@router.post("",response_model=TeamOut,status_code=201)
def create_team(payload:TeamCreate,db:Session=Depends(get_db),user:User=Depends(admin_only)):
    team=Team(registration_id=payload.registration_id.strip(),name=payload.name.strip(),college=payload.college.strip(),
        participants=[Participant(**p.model_dump()) for p in payload.participants])
    db.add(team)
    try:
        db.flush(); log(db,user,"team.create",f"team:{team.registration_id}",team.name); db.commit()
    except IntegrityError:
        db.rollback(); raise HTTPException(409,"Registration ID already exists or leader rule violated")
    db.refresh(team); return team
@router.get("",response_model=list[TeamOut])
def list_teams(db:Session=Depends(get_db)):
    return db.scalars(select(Team).options(selectinload(Team.participants),selectinload(Team.qr_passes)).order_by(Team.id)).all()
@router.get("/{team_id}",response_model=TeamOut)
def get_team(team_id:int,db:Session=Depends(get_db)):
    return _team(db,team_id)
@router.patch("/{team_id}",response_model=TeamOut)
def update_team(team_id:int,payload:TeamUpdate,db:Session=Depends(get_db),user:User=Depends(admin_only)):
    team=_team(db,team_id); changes=[]
    for field in ("registration_id","name","college"):
        val=getattr(payload,field)
        if val is not None and val.strip()!=getattr(team,field):
            changes.append(f"{field}: {getattr(team,field)} -> {val.strip()}")
            setattr(team,field,val.strip())
    log(db,user,"team.update",f"team:{team.registration_id}","; ".join(changes) or "no change")
    try: db.commit()
    except IntegrityError:
        db.rollback(); raise HTTPException(409,"Registration ID already exists")
    db.refresh(team); return team
@router.delete("/{team_id}")
def delete_team(team_id:int,db:Session=Depends(get_db),user:User=Depends(admin_only)):
    team=_team(db,team_id)
    log(db,user,"team.delete",f"team:{team.registration_id}",
        f"{team.name}, {len(team.participants)} member(s) deleted")
    db.delete(team); db.commit()
    return {"ok":True,"deleted":team.registration_id}
@router.post("/{team_id}/cancel",response_model=TeamOut)
def cancel_team(team_id:int,db:Session=Depends(get_db),user:User=Depends(admin_only)):
    team=_team(db,team_id)
    if team.status!="cancelled":
        team.status="cancelled"; team.cancelled_at=datetime.now(timezone.utc)
        for q in team.qr_passes:
            if q.is_active: q.is_active=False; q.revoked_at=team.cancelled_at
        log(db,user,"team.cancel",f"team:{team.registration_id}",team.name)
        db.commit(); db.refresh(team)
    return team
@router.post("/{team_id}/reactivate",response_model=TeamOut)
def reactivate_team(team_id:int,db:Session=Depends(get_db),user:User=Depends(admin_only)):
    team=_team(db,team_id); team.status="active"; team.cancelled_at=None
    log(db,user,"team.reactivate",f"team:{team.registration_id}",team.name)
    db.commit(); db.refresh(team); return team
@router.post("/{team_id}/participants",response_model=TeamOut,status_code=201)
def add_participant(team_id:int,payload:ParticipantCreate,db:Session=Depends(get_db),user:User=Depends(admin_only)):
    team=_team(db,team_id)
    if len(team.participants)>=4: raise HTTPException(422,"Team already has 4 members (maximum)")
    if payload.is_leader: raise HTTPException(422,"Use leader replace to change the leader")
    p=Participant(team_id=team.id,**payload.model_dump()); db.add(p)
    log(db,user,"participant.add",f"team:{team.registration_id}",p.name)
    db.commit(); db.refresh(team); return team
@router.patch("/{team_id}/participants/{participant_id}",response_model=TeamOut)
def update_participant(team_id:int,participant_id:int,payload:ParticipantUpdate,db:Session=Depends(get_db),user:User=Depends(admin_only)):
    team=_team(db,team_id)
    p=next((x for x in team.participants if x.id==participant_id),None)
    if not p: raise HTTPException(404,"Participant not found in this team")
    data=payload.model_dump(exclude_unset=True)
    if data.get("name"): p.name=data["name"].strip()
    if "email" in data: p.email=data["email"]
    if "phone" in data: p.phone=data["phone"]
    log(db,user,"participant.update",f"team:{team.registration_id}",p.name)
    db.commit(); db.refresh(team); return team
@router.delete("/{team_id}/participants/{participant_id}",response_model=TeamOut)
def remove_participant(team_id:int,participant_id:int,db:Session=Depends(get_db),user:User=Depends(admin_only)):
    team=_team(db,team_id)
    p=next((x for x in team.participants if x.id==participant_id),None)
    if not p: raise HTTPException(404,"Participant not found in this team")
    if len(team.participants)<=1: raise HTTPException(422,"Team must keep at least 1 member")
    if p.is_leader: raise HTTPException(422,"Replace the leader first, then remove this member")
    log(db,user,"participant.remove",f"team:{team.registration_id}",p.name)
    db.delete(p); db.commit(); db.refresh(team); return team
@router.post("/{team_id}/leader",response_model=TeamOut)
def replace_leader(team_id:int,payload:LeaderIn,db:Session=Depends(get_db),user:User=Depends(admin_only)):
    team=_team(db,team_id)
    new=next((x for x in team.participants if x.id==payload.participant_id),None)
    if not new: raise HTTPException(404,"Participant not found in this team")
    old=next((x for x in team.participants if x.is_leader),None)
    if old and old.id!=new.id:
        old.is_leader=False; db.flush()  # partial unique index: clear first
    new.is_leader=True
    log(db,user,"team.leader_replace",f"team:{team.registration_id}",
        f"{old.name if old else '-'} -> {new.name}")
    db.commit(); db.refresh(team); return team

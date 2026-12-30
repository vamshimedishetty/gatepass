from datetime import datetime, time
from pydantic import BaseModel, Field, field_validator
from app.schemas.qr_pass import QrLookupOut
from app.schemas.attendance import AdmittedMember

class EntryRulesOut(BaseModel):
    reentry_enabled: bool
    reentry_start: time | None = None
    reentry_end: time | None = None
class EntryRulesIn(EntryRulesOut):
    pass
class MovementIn(BaseModel):
    token: str = Field(min_length=1)
    participant_ids: list[int] = Field(min_length=1,max_length=4)
    action: str
    @field_validator("action")
    @classmethod
    def check(cls,v):
        if v not in ("exit","reentry"): raise ValueError("action must be exit or reentry")
        return v
    @field_validator("participant_ids")
    @classmethod
    def uniq(cls,v): return list(dict.fromkeys(v))
class MovementOut(BaseModel):
    action: str
    moved: list[str]
    skipped: list[str]
    lookup: QrLookupOut
class ManualAdmissionIn(BaseModel):
    team_id: int
    participant_ids: list[int] = Field(min_length=1,max_length=4)
    reason: str = Field(min_length=3,max_length=500)
    @field_validator("participant_ids")
    @classmethod
    def uniq(cls,v): return list(dict.fromkeys(v))
class ManualAdmissionOut(BaseModel):
    admitted: list[AdmittedMember]
    already_entered: list[AdmittedMember]
    lookup: QrLookupOut
class AuditItem(BaseModel):
    id:int; actor_name:str; actor_role:str; action:str; entity:str; details:str
    created_at:datetime; created_at_ist:str
class MovementHistoryItem(BaseModel):
    id:int; participant_name:str; team_name:str; registration_id:str
    event_type:str; volunteer_name:str; created_at:datetime; created_at_ist:str

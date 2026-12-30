from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field, field_validator

def _strip(v: str) -> str:
    v = v.strip()
    if not v:
        raise ValueError("This field is required")
    return v

class AnnouncementIn(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    body: str = Field(min_length=1, max_length=2000)
    priority: Literal["normal", "urgent"] = "normal"
    _t = field_validator("title", "body")(_strip)

class AnnouncementOut(BaseModel):
    id: int; title: str; body: str; priority: str
    author_name: str; author_role: str
    created_at: datetime; created_at_ist: str; is_read: bool

class AnnouncementListOut(BaseModel):
    announcements: list[AnnouncementOut]
    unread_count: int

class HelpRequestIn(BaseModel):
    category: Literal["invalid_qr", "id_mismatch", "crowd", "technical", "medical", "other"] = "other"
    message: str = Field(min_length=3, max_length=1000)
    team_id: int | None = None
    _m = field_validator("message")(_strip)

class HelpRequestOut(BaseModel):
    id: int; category: str; message: str
    team_id: int | None; team_name: str | None; registration_id: str | None
    requester_name: str; requester_role: str; status: str
    resolved_by_name: str | None; resolution_note: str
    created_at: datetime; created_at_ist: str
    resolved_at: datetime | None; resolved_at_ist: str | None

class ResolveIn(BaseModel):
    resolution_note: str = Field(default="", max_length=1000)

class TeamNoteIn(BaseModel):
    admin_note: str = Field(default="", max_length=1000)

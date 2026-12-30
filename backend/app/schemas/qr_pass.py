from datetime import datetime

from pydantic import BaseModel, ConfigDict


class QrPassOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    team_id: int
    token: str
    is_active: bool
    created_at: datetime


class LookupMember(BaseModel):
    """What a volunteer sees after scanning. No phone/email on purpose."""

    id: int
    name: str
    is_leader: bool
    entry_status: str = "not_entered"  # entered | not_entered (real, M6)
    checked_in_at: datetime | None = None
    checked_in_at_ist: str | None = None
    volunteer_name: str | None = None
    presence: str = "not_entered"  # inside | outside | not_entered
    last_movement_ist: str | None = None


class QrLookupOut(BaseModel):
    team_id: int
    registration_id: str
    team_name: str
    college: str
    leader_name: str | None
    member_count: int
    checked_in_count: int = 0
    pass_status: str
    team_status: str = 'active'
    inside_count: int = 0
    admin_note: str = ""
    members: list[LookupMember]

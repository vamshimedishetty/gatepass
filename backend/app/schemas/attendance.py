from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.schemas.qr_pass import QrLookupOut


class ConfirmEntryIn(BaseModel):
    token: str = Field(min_length=1)
    participant_ids: list[int] = Field(min_length=1, max_length=4)
    volunteer_name: str = Field(default="", max_length=120)  # ignored since M8; identity comes from login


    @field_validator("participant_ids")
    @classmethod
    def unique_ids(cls, v: list[int]) -> list[int]:
        return list(dict.fromkeys(v))


class AdmittedMember(BaseModel):
    id: int
    name: str
    is_leader: bool
    checked_in_at: datetime
    checked_in_at_ist: str
    volunteer_name: str


class ConfirmEntryOut(BaseModel):
    team_id: int
    registration_id: str
    team_name: str
    admitted: list[AdmittedMember]
    already_entered: list[AdmittedMember]
    checked_in_count: int
    member_count: int
    lookup: QrLookupOut


class AttendanceItem(BaseModel):
    id: int
    participant_id: int
    participant_name: str
    is_leader: bool
    team_id: int
    team_name: str
    registration_id: str
    college: str
    volunteer_name: str
    checked_in_at: datetime
    checked_in_at_ist: str


class RecentActivity(BaseModel):
    participant_name: str
    team_name: str
    registration_id: str
    volunteer_name: str
    checked_in_at: datetime
    checked_in_at_ist: str


class DashboardStats(BaseModel):
    total_teams: int
    total_participants: int
    passes_generated: int
    checked_in: int
    yet_to_arrive: int
    partial_teams: int
    fully_checked_in_teams: int
    not_arrived_teams: int
    currently_inside: int = 0
    currently_outside: int = 0
    exit_count: int = 0
    reentry_count: int = 0
    recent_activity: list[RecentActivity]


class DashboardTeam(BaseModel):
    id: int
    registration_id: str
    name: str
    college: str
    leader_name: str | None
    member_count: int
    checked_in_count: int
    status: str  # not_arrived | partial | full
    pass_generated: bool

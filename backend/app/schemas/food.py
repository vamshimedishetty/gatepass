from datetime import datetime
from pydantic import BaseModel, Field, field_validator, model_validator

class MealCreateIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    starts_at: datetime
    ends_at: datetime
    only_entered: bool = True
    @model_validator(mode="after")
    def window_ok(self):
        if self.ends_at <= self.starts_at:
            raise ValueError("Meal end time must be after start time")
        return self

class MealUpdateIn(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    only_entered: bool | None = None
    is_active: bool | None = None

class MealOut(BaseModel):
    id: int; name: str; starts_at: datetime; ends_at: datetime
    starts_at_ist: str; ends_at_ist: str
    only_entered: bool; is_active: bool
    status: str  # upcoming | open | closed | inactive
    redeemed_count: int; eligible_count: int; remaining_count: int

class FoodMember(BaseModel):
    id: int; name: str; is_leader: bool
    entry_status: str; presence: str
    redeemed: bool; redeemed_at_ist: str | None = None
    volunteer_name: str | None = None
    eligible: bool; ineligible_reason: str | None = None

class FoodLookupOut(BaseModel):
    meal: MealOut
    team_id: int; registration_id: str; team_name: str; college: str
    leader_name: str | None; admin_note: str = ""
    members: list[FoodMember]

class RedeemIn(BaseModel):
    token: str = Field(min_length=1, max_length=512)
    meal_session_id: int
    participant_ids: list[int] = Field(min_length=1, max_length=4)
    @field_validator("participant_ids")
    @classmethod
    def unique_ids(cls, v): return list(dict.fromkeys(v))

class RedeemedMember(BaseModel):
    id: int; name: str; is_leader: bool; redeemed_at_ist: str; volunteer_name: str

class RedeemOut(BaseModel):
    meal_id: int; meal_name: str; team_id: int; team_name: str
    registration_id: str
    redeemed: list[RedeemedMember]
    already_redeemed: list[RedeemedMember]
    skipped: list[dict]
    lookup: FoodLookupOut

class MealStats(BaseModel):
    meals: list[MealOut]
    total_redeemed: int
    open_meals: int

from datetime import datetime
from pydantic import BaseModel, Field, model_validator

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

class MealSlot(BaseModel):
    meal_id: int; name: str; status: str
    redeemed: bool; redeemed_at_ist: str | None = None

class RedeemIn(BaseModel):
    token: str = Field(min_length=4, max_length=512)

class OverrideIn(BaseModel):
    token: str = Field(min_length=4, max_length=512)
    meal_session_id: int
    reason: str = Field(min_length=3, max_length=500)

class RedeemOut(BaseModel):
    # redeemed | already_redeemed | no_session | not_eligible | invalid
    status: str
    message: str
    meal_id: int | None = None; meal_name: str | None = None
    participant_id: int | None = None; participant_name: str | None = None
    is_leader: bool = False
    team_id: int | None = None; team_name: str | None = None
    registration_id: str | None = None; college: str | None = None
    redeemed_at_ist: str | None = None
    volunteer_name: str | None = None
    is_override: bool = False
    meals: list[MealSlot] = []
    remaining_meals: list[str] = []

class FoodStats(BaseModel):
    meals: list[MealOut]
    total_redeemed: int
    open_meal: str | None = None
    food_passes_generated: int
    total_participants: int

class SendFoodIn(BaseModel):
    team_ids: list[int] | None = None

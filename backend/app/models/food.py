from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, Text, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.session import Base

class FoodPass(Base):
    """One food QR per participant (separate from team entry QR).
    QR encodes GATEPASS-FOOD:v1:<token> only, no personal data.
    Exactly one active food pass per participant (partial unique index)."""
    __tablename__ = "food_passes"
    __table_args__ = (Index("uq_one_active_food_pass_per_participant", "participant_id",
                            unique=True, postgresql_where=text("is_active = true"),
                            sqlite_where=text("is_active = 1")),)
    id: Mapped[int] = mapped_column(primary_key=True)
    participant_id: Mapped[int] = mapped_column(ForeignKey("participants.id", ondelete="CASCADE"), index=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id", ondelete="CASCADE"), index=True)
    token: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    participant: Mapped["Participant"] = relationship()  # noqa: F821
    team: Mapped["Team"] = relationship()  # noqa: F821

class MealSession(Base):
    """One meal window e.g. Lunch. Times stored UTC; admin enters IST.
    Active sessions may not overlap (enforced in service), so at any
    moment at most one meal can be redeemed."""
    __tablename__ = "meal_sessions"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), index=True)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    only_entered: Mapped[bool] = mapped_column(Boolean, default=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    created_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class MealRedemption(Base):
    """One member taking one meal. UNIQUE(meal, participant) is the
    database duplicate block under simultaneous scans."""
    __tablename__ = "meal_redemptions"
    __table_args__ = (UniqueConstraint("meal_session_id", "participant_id", name="uq_one_meal_per_participant"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    meal_session_id: Mapped[int] = mapped_column(ForeignKey("meal_sessions.id", ondelete="CASCADE"), index=True)
    participant_id: Mapped[int] = mapped_column(ForeignKey("participants.id", ondelete="CASCADE"), index=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id", ondelete="CASCADE"), index=True)
    food_pass_id: Mapped[int | None] = mapped_column(ForeignKey("food_passes.id", ondelete="SET NULL"), nullable=True)
    volunteer_name: Mapped[str] = mapped_column(String(120))
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    is_override: Mapped[bool] = mapped_column(Boolean, default=False)
    override_reason: Mapped[str] = mapped_column(Text, default="")
    redeemed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True)

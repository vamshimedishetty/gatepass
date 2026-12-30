from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.database.session import Base

class MealSession(Base):
    """One food counter window, e.g. Lunch Day 1 (Milestone 12).
    Times are stored UTC; admin enters IST in the UI."""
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
    database duplicate block — same QR scanned twice cannot feed twice."""
    __tablename__ = "meal_redemptions"
    __table_args__ = (UniqueConstraint("meal_session_id", "participant_id", name="uq_one_meal_per_participant"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    meal_session_id: Mapped[int] = mapped_column(ForeignKey("meal_sessions.id", ondelete="CASCADE"), index=True)
    participant_id: Mapped[int] = mapped_column(ForeignKey("participants.id", ondelete="CASCADE"), index=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id", ondelete="CASCADE"), index=True)
    qr_pass_id: Mapped[int | None] = mapped_column(ForeignKey("qr_passes.id", ondelete="SET NULL"), nullable=True)
    volunteer_name: Mapped[str] = mapped_column(String(120))
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    redeemed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True)

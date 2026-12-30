from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


class AttendanceRecord(Base):
    """First entry of one participant (Milestone 6).

    Exactly one record per participant: the unique constraint on
    participant_id is the database-level duplicate-entry block, so even
    two volunteers confirming the same member at the same moment cannot
    create two entries. Exit/re-entry history arrives in a later
    milestone as separate records; this table is first attendance only.
    """

    __tablename__ = "attendance_records"

    id: Mapped[int] = mapped_column(primary_key=True)
    participant_id: Mapped[int] = mapped_column(
        ForeignKey("participants.id", ondelete="CASCADE"), unique=True, index=True
    )
    team_id: Mapped[int] = mapped_column(
        ForeignKey("teams.id", ondelete="CASCADE"), index=True
    )
    qr_pass_id: Mapped[int | None] = mapped_column(
        ForeignKey("qr_passes.id", ondelete="SET NULL"), nullable=True
    )
    # Placeholder until auth (Milestone 8): volunteer types their name.
    volunteer_name: Mapped[str] = mapped_column(String(120))
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    checked_in_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )

    participant: Mapped["Participant"] = relationship()  # noqa: F821
    team: Mapped["Team"] = relationship()  # noqa: F821

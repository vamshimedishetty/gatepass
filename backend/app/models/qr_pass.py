from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


class QrPass(Base):
    """One QR entry pass for a team.

    The QR code itself encodes only an unpredictable token (no personal
    data). Exactly one pass per team may be active at a time; this is
    enforced in the database by a partial unique index, so even two
    simultaneous generate requests cannot create two active passes.
    Revoked passes are kept for history (revocation UI comes later).
    """

    __tablename__ = "qr_passes"
    __table_args__ = (
        Index(
            "uq_one_active_qr_pass_per_team",
            "team_id",
            unique=True,
            postgresql_where=text("is_active = true"),
            sqlite_where=text("is_active = 1"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    team_id: Mapped[int] = mapped_column(
        ForeignKey("teams.id", ondelete="CASCADE"), index=True
    )
    token: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    team: Mapped["Team"] = relationship(back_populates="qr_passes")  # noqa: F821

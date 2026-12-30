from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.session import Base


class ImportHistory(Base):
    """One record per committed import. file_hash blocks accidental re-import
    of the exact same file."""

    __tablename__ = "import_history"

    id: Mapped[int] = mapped_column(primary_key=True)
    filename: Mapped[str] = mapped_column(String(255))
    file_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    sheet_format: Mapped[str] = mapped_column(String(32))  # team | participant
    rows_total: Mapped[int] = mapped_column(Integer, default=0)
    teams_created: Mapped[int] = mapped_column(Integer, default=0)
    participants_created: Mapped[int] = mapped_column(Integer, default=0)
    teams_skipped: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(32), default="completed")
    errors_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

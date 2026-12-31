from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.database.session import Base

class PassDelivery(Base):
    """One distribution attempt (email send/resend or WhatsApp link opened).
    History is append-only; latest row per team+channel is current status."""
    __tablename__ = "pass_deliveries"
    id: Mapped[int] = mapped_column(primary_key=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id", ondelete="CASCADE"), index=True)
    qr_pass_id: Mapped[int | None] = mapped_column(ForeignKey("qr_passes.id", ondelete="SET NULL"), nullable=True)
    channel: Mapped[str] = mapped_column(String(16), index=True)  # email | whatsapp
    kind: Mapped[str] = mapped_column(String(16), default="entry", index=True)  # entry | food
    recipient: Mapped[str] = mapped_column(String(200), default="")
    status: Mapped[str] = mapped_column(String(24), index=True)  # mock_sent|sent|failed|link_opened|skipped
    attempts: Mapped[int] = mapped_column(Integer, default=1)
    last_error: Mapped[str] = mapped_column(Text, default="")
    actor_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    actor_name: Mapped[str] = mapped_column(String(120), default="system")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

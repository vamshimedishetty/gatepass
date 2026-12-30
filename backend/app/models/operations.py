from datetime import datetime, time, timezone
from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text, Time
from sqlalchemy.orm import Mapped, mapped_column
from app.database.session import Base

class EntryEvent(Base):
    """Exit / re-entry history for one participant (Milestone 9).
    First entry stays in attendance_records (unique = duplicate block);
    movements after that are appended here, never edited."""
    __tablename__="entry_events"
    id:Mapped[int]=mapped_column(primary_key=True)
    participant_id:Mapped[int]=mapped_column(ForeignKey("participants.id",ondelete="CASCADE"),index=True)
    team_id:Mapped[int]=mapped_column(ForeignKey("teams.id",ondelete="CASCADE"),index=True)
    event_type:Mapped[str]=mapped_column(String(16),index=True)  # exit | reentry
    user_id:Mapped[int|None]=mapped_column(ForeignKey("users.id",ondelete="SET NULL"),nullable=True)
    volunteer_name:Mapped[str]=mapped_column(String(120))
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc),index=True)

class EventConfig(Base):
    """Singleton (id=1) entry rules the admin controls."""
    __tablename__="event_config"
    id:Mapped[int]=mapped_column(primary_key=True)
    reentry_enabled:Mapped[bool]=mapped_column(Boolean,default=True)
    reentry_start:Mapped[time|None]=mapped_column(Time,nullable=True)  # IST wall time
    reentry_end:Mapped[time|None]=mapped_column(Time,nullable=True)
    updated_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc))

class AuditLog(Base):
    __tablename__="audit_logs"
    id:Mapped[int]=mapped_column(primary_key=True)
    actor_user_id:Mapped[int|None]=mapped_column(ForeignKey("users.id",ondelete="SET NULL"),nullable=True,index=True)
    actor_name:Mapped[str]=mapped_column(String(120))
    actor_role:Mapped[str]=mapped_column(String(20))
    action:Mapped[str]=mapped_column(String(64),index=True)
    entity:Mapped[str]=mapped_column(String(120))
    details:Mapped[str]=mapped_column(Text,default="")
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc),index=True)

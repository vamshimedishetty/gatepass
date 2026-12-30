from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.session import Base
class Team(Base):
    __tablename__="teams"
    id:Mapped[int]=mapped_column(primary_key=True)
    registration_id:Mapped[str]=mapped_column(String(64),unique=True,index=True)
    name:Mapped[str]=mapped_column(String(160))
    college:Mapped[str]=mapped_column(String(200))
    status:Mapped[str]=mapped_column(String(20),default="active",index=True)
    cancelled_at:Mapped[datetime|None]=mapped_column(DateTime(timezone=True),nullable=True)
    admin_note:Mapped[str]=mapped_column(Text,default="")
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc))
    participants:Mapped[list["Participant"]]=relationship(back_populates="team",cascade="all, delete-orphan",order_by="Participant.id")
    qr_passes:Mapped[list["QrPass"]]=relationship(back_populates="team",cascade="all, delete-orphan",order_by="QrPass.id")
    @property
    def qr_pass(self):
        return next((q for q in self.qr_passes if q.is_active),None)
class Participant(Base):
    __tablename__="participants"
    __table_args__=(Index("uq_one_leader_per_team","team_id",unique=True,postgresql_where=text("is_leader = true"),sqlite_where=text("is_leader = 1")),)
    id:Mapped[int]=mapped_column(primary_key=True)
    team_id:Mapped[int]=mapped_column(ForeignKey("teams.id",ondelete="CASCADE"),index=True)
    name:Mapped[str]=mapped_column(String(160))
    email:Mapped[str|None]=mapped_column(String(200),nullable=True)
    phone:Mapped[str|None]=mapped_column(String(32),nullable=True)
    is_leader:Mapped[bool]=mapped_column(Boolean,default=False)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc))
    team:Mapped[Team]=relationship(back_populates="participants")

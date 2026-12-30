from datetime import datetime
from pydantic import BaseModel

class VerifyRow(BaseModel):
    team_id: int; registration_id: str; team_name: str; college: str
    leader_name: str; leader_email: str | None; leader_phone: str | None
    member_count: int; team_status: str; has_qr_pass: bool
    ready_email: bool; ready_whatsapp: bool; issues: list[str]
    email_status: str | None; whatsapp_status: str | None
    last_sent_at: datetime | None

class VerifyOut(BaseModel):
    mail_mode: str; total_teams: int; ready_email: int; ready_whatsapp: int
    missing_pass: int; rows: list[VerifyRow]

class SendIn(BaseModel):
    team_ids: list[int] | None = None  # None = all active teams

class SendResultRow(BaseModel):
    team_id: int; registration_id: str; recipient: str; status: str; error: str = ""

class SendOut(BaseModel):
    mail_mode: str; attempted: int; sent: int; mock_sent: int; failed: int; skipped: int
    rows: list[SendResultRow]

class WhatsAppOut(BaseModel):
    team_id: int; registration_id: str; phone: str; message: str; wa_link: str; status: str

class DeliveryOut(BaseModel):
    id: int; team_id: int; registration_id: str; channel: str; recipient: str
    status: str; attempts: int; last_error: str; actor_name: str
    created_at: datetime; sent_at: datetime | None

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ImportMemberPreview(BaseModel):
    name: str
    email: str | None
    phone: str | None
    is_leader: bool


class ImportTeamPreview(BaseModel):
    registration_id: str
    name: str
    college: str
    participants: list[ImportMemberPreview]


class ImportErrorOut(BaseModel):
    row: int
    registration_id: str | None
    message: str


class ImportPreviewOut(BaseModel):
    filename: str
    file_hash: str
    already_imported: bool
    sheet_format: str
    headers: list[str]
    fields: list[str]
    required_fields: list[str]
    mapping: dict[str, str | None]
    rows_total: int
    valid_teams: list[ImportTeamPreview]
    errors: list[ImportErrorOut]


class ImportCommitOut(BaseModel):
    import_id: int
    filename: str
    sheet_format: str
    rows_total: int
    teams_created: int
    participants_created: int
    teams_skipped: int
    errors: list[ImportErrorOut]


class ImportHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    filename: str
    sheet_format: str
    rows_total: int
    teams_created: int
    participants_created: int
    teams_skipped: int
    status: str
    created_at: datetime


class BulkQrOut(BaseModel):
    total_teams: int
    created: int
    already_existing: int

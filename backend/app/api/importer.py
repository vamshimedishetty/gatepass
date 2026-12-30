"""Import endpoints (Milestone 4): preview -> commit, history, bulk QR."""
import json

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.import_history import ImportHistory
from app.models.team import Participant, Team
from app.schemas.importer import (
    BulkQrOut,
    ImportCommitOut,
    ImportHistoryOut,
    ImportPreviewOut,
)
from app.services import importer as svc
from app.services.qr_pass import get_or_create_active_pass
from app.api.auth import admin_only

router = APIRouter(prefix="/api/import", tags=["import"], dependencies=[Depends(admin_only)])
MAX_UPLOAD_BYTES = 10 * 1024 * 1024


async def _read_upload(file: UploadFile) -> bytes:
    data = await file.read()
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "File too large (max 10 MB)")
    if not data:
        raise HTTPException(400, "File is empty")
    return data


def _prepare(filename, data, sheet_format, mapping_json, db):
    try:
        headers, rows = svc.parse_file(filename, data)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    fmt = sheet_format if sheet_format in ("team", "participant") else svc.detect_format(headers)
    fields = svc.TEAM_FIELDS if fmt == "team" else svc.PARTICIPANT_FIELDS
    if mapping_json:
        try:
            given = json.loads(mapping_json)
        except json.JSONDecodeError:
            raise HTTPException(400, "mapping must be valid JSON")
        mapping = {f: (given.get(f) if given.get(f) in headers else None) for f in fields}
    else:
        mapping = svc.suggest_mapping(headers, fmt)
    existing = set(db.scalars(select(Team.registration_id)).all())
    valid, errors = svc.build_teams(rows, mapping, fmt, existing)
    return headers, rows, fmt, fields, mapping, valid, errors


@router.post("/preview", response_model=ImportPreviewOut)
async def preview_import(
    file: UploadFile = File(...),
    sheet_format: str = Form("auto"),
    mapping: str | None = Form(None),
    db: Session = Depends(get_db),
):
    """Parse + validate only. Writes nothing to the database."""
    data = await _read_upload(file)
    headers, rows, fmt, fields, used_mapping, valid, errors = _prepare(
        file.filename or "upload", data, sheet_format, mapping, db
    )
    digest = svc.file_hash(data)
    already = db.scalar(
        select(ImportHistory).where(ImportHistory.file_hash == digest)
    ) is not None
    return ImportPreviewOut(
        filename=file.filename or "upload",
        file_hash=digest,
        already_imported=already,
        sheet_format=fmt,
        headers=headers,
        fields=fields,
        required_fields=svc.REQUIRED[fmt],
        mapping=used_mapping,
        rows_total=len(rows),
        valid_teams=valid,
        errors=errors,
    )


@router.post("/commit", response_model=ImportCommitOut, status_code=201)
async def commit_import(
    file: UploadFile = File(...),
    sheet_format: str = Form("auto"),
    mapping: str | None = Form(None),
    db: Session = Depends(get_db),
):
    """Import valid teams from the previewed file. Same file twice = 409."""
    data = await _read_upload(file)
    digest = svc.file_hash(data)
    if db.scalar(select(ImportHistory).where(ImportHistory.file_hash == digest)):
        raise HTTPException(
            409, "This exact file was already imported. Duplicate import blocked."
        )
    headers, rows, fmt, fields, used_mapping, valid, errors = _prepare(
        file.filename or "upload", data, sheet_format, mapping, db
    )
    missing = [f for f in svc.REQUIRED[fmt] if not used_mapping.get(f)]
    if missing:
        raise HTTPException(
            400, f"Required columns not mapped: {', '.join(missing)}. "
                 "Fix the column mapping and preview again."
        )
    if not valid:
        raise HTTPException(400, "No valid teams to import. Fix the errors shown in preview.")
    participants_created = 0
    for t in valid:
        team = Team(
            registration_id=t["registration_id"], name=t["name"], college=t["college"],
            participants=[Participant(**p) for p in t["participants"]],
        )
        db.add(team)
        participants_created += len(t["participants"])
    skipped_regs = {e["registration_id"] for e in errors if e["registration_id"]}
    history = ImportHistory(
        filename=file.filename or "upload", file_hash=digest, sheet_format=fmt,
        rows_total=len(rows), teams_created=len(valid),
        participants_created=participants_created,
        teams_skipped=len(skipped_regs), status="completed",
        errors_json=json.dumps(errors) if errors else None,
    )
    db.add(history)
    db.commit()
    db.refresh(history)
    return ImportCommitOut(
        import_id=history.id, filename=history.filename, sheet_format=fmt,
        rows_total=len(rows), teams_created=len(valid),
        participants_created=participants_created,
        teams_skipped=len(skipped_regs), errors=errors,
    )


@router.get("/history", response_model=list[ImportHistoryOut])
def import_history(db: Session = Depends(get_db)):
    return db.scalars(
        select(ImportHistory).order_by(ImportHistory.id.desc()).limit(50)
    ).all()


@router.post("/bulk-qr", response_model=BulkQrOut)
def bulk_generate_qr(db: Session = Depends(get_db)):
    """Generate QR passes for every team that does not have one yet.

    Idempotent: teams with an active pass keep the same pass. Distribution
    (email/WhatsApp one-click after verification) is a later milestone;
    nothing is sent from here.
    """
    teams = db.scalars(select(Team).order_by(Team.id)).all()
    created = 0
    for team in teams:
        _, was_created = get_or_create_active_pass(db, team)
        created += int(was_created)
    return BulkQrOut(
        total_teams=len(teams), created=created,
        already_existing=len(teams) - created,
    )

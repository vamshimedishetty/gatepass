"""Restore a backup_db.py JSON file into an EMPTY database (Milestone 10).

Safety: refuses to run if teams table already has rows, unless --force.
Run `alembic upgrade head` first so tables exist.
    python scripts/restore_db.py backups/gatepass-backup-YYYYMMDD-HHMMSS.json [--force]
"""
import json, sys
from datetime import datetime, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from sqlalchemy import Boolean, DateTime, Time, func, insert, select
import app.models  # noqa
from app.database.session import Base, SessionLocal

def coerce(table, row):
    out = {}
    for col in table.columns:
        v = row.get(col.name)
        if isinstance(v, str) and isinstance(col.type, DateTime):
            v = datetime.fromisoformat(v)
        elif isinstance(v, str) and isinstance(col.type, Time):
            v = time.fromisoformat(v)
        elif isinstance(v, int) and isinstance(col.type, Boolean):
            v = bool(v)
        out[col.name] = v
    return out

def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    force = "--force" in sys.argv
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    db = SessionLocal()
    teams = Base.metadata.tables["teams"]
    existing = db.scalar(select(func.count()).select_from(teams))
    if existing and not force:
        print(f"Refusing: teams already has {existing} rows. Use --force only on a throwaway DB.")
        sys.exit(1)
    for table in Base.metadata.sorted_tables:  # FK-safe order
        rows = [coerce(table, r) for r in data.get(table.name, [])]
        if rows:
            db.execute(insert(table), rows)
        print(f"{table.name}: restored {len(rows)} rows")
    db.commit(); db.close()
    print("Restore complete. Login accounts and QR passes are back as backed up.")

if __name__ == "__main__":
    main()

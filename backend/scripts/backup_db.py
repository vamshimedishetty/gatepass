"""Backup all app tables to a timestamped JSON file (Milestone 10).

Works against Supabase PostgreSQL or SQLite via DATABASE_URL in .env.
No pg_dump install needed. Usage:
    python scripts/backup_db.py [output-folder]
Keep backups private: they contain leader emails/phones and QR tokens.
"""
import json, sys
from datetime import date, datetime, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from sqlalchemy import select
import app.models  # noqa
from app.database.session import Base, SessionLocal

def default(o):
    if isinstance(o, (datetime, date, time)):
        return o.isoformat()
    return str(o)

def main():
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("backups")
    out_dir.mkdir(parents=True, exist_ok=True)
    db = SessionLocal()
    data = {}
    for table in Base.metadata.sorted_tables:
        rows = db.execute(select(table)).mappings().all()
        data[table.name] = [dict(r) for r in rows]
        print(f"{table.name}: {len(rows)} rows")
    db.close()
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    path = out_dir / f"gatepass-backup-{stamp}.json"
    path.write_text(json.dumps(data, default=default, indent=1), encoding="utf-8")
    print(f"Backup written: {path}")

if __name__ == "__main__":
    main()

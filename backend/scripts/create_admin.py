"""Create the first admin. Run from backend folder:
    python scripts/create_admin.py
Asks username/display name, password via hidden prompt (or ADMIN_PASSWORD env).
No password is hardcoded or printed."""
import getpass, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sqlalchemy import select
from app.core.security import hash_password
from app.database.session import SessionLocal
from app.models.user import User

def main():
    username = os.getenv("ADMIN_USERNAME") or input("Admin username: ").strip()
    display = os.getenv("ADMIN_DISPLAY_NAME") or input("Display name: ").strip() or username
    password = os.getenv("ADMIN_PASSWORD") or getpass.getpass("Admin password (min 8 chars): ")
    if len(password) < 8:
        raise SystemExit("Password must be at least 8 characters")
    db = SessionLocal()
    existing = db.scalar(select(User).where(User.username == username))
    if existing:
        existing.password_hash = hash_password(password)
        existing.role = "admin"; existing.is_active = True
        db.commit(); print(f"Admin '{username}' password reset and activated.")
    else:
        db.add(User(username=username, display_name=display,
                    password_hash=hash_password(password), role="admin"))
        db.commit(); print(f"Admin '{username}' created. Login at the frontend.")

if __name__ == "__main__":
    main()

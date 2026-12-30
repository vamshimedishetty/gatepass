import os, tempfile
# Unit tests use a throwaway SQLite file; production/dev uses Supabase PostgreSQL via DATABASE_URL.
os.environ["DATABASE_URL"] = "sqlite:///" + tempfile.mktemp(suffix=".db")

def seed_user(username="admin", role="admin", password="test-password-123", display=None):
    from app.core.security import hash_password
    from app.database.session import SessionLocal
    from app.models.user import User
    db = SessionLocal()
    u = User(username=username, display_name=display or username.title(),
             password_hash=hash_password(password), role=role)
    db.add(u); db.commit(); db.close()
    return password

def login_headers(client, username="admin", password="test-password-123"):
    r = client.post("/api/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}

def admin_client(c):
    seed_user()
    c.headers.update(login_headers(c))
    return c

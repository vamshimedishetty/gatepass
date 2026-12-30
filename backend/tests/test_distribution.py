import io, os, tempfile, zipfile
os.environ.setdefault("DATABASE_URL", "sqlite:///" + tempfile.mktemp(suffix=".db"))
os.environ["MAIL_MODE"] = "mock"  # tests must never send real mail
import pytest
from fastapi.testclient import TestClient
from app.database.session import Base, engine
from app.main import app
import app.models as _models  # noqa

@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine); Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        from tests.conftest import admin_client
        yield admin_client(c)

def make_team(client, reg, email=None, phone=None):
    r = client.post("/api/teams", json={
        "registration_id": reg, "name": f"Team {reg}", "college": "College A",
        "participants": [{"name": "Leader One", "email": email, "phone": phone, "is_leader": True},
                         {"name": "Member Two", "is_leader": False}]})
    assert r.status_code == 201, r.text
    return r.json()["id"]

def test_verify_list_flags_missing_contacts(client):
    make_team(client, "DIST-1", email="leader1@example.com", phone="9000000000")
    make_team(client, "DIST-2")  # no email, no phone
    r = client.get("/api/distribution/verify"); assert r.status_code == 200, r.text
    data = r.json()
    assert data["mail_mode"] == "mock" and data["total_teams"] == 2
    assert data["ready_email"] == 1 and data["ready_whatsapp"] == 1
    rows = {row["registration_id"]: row for row in data["rows"]}
    assert rows["DIST-1"]["ready_email"] and rows["DIST-1"]["ready_whatsapp"]
    assert not rows["DIST-2"]["ready_email"]
    assert any("email" in i for i in rows["DIST-2"]["issues"])

def test_bulk_generate_then_mock_send_all(client):
    r = client.post("/api/distribution/bulk-generate"); assert r.status_code == 200, r.text
    assert r.json() == {"total_teams": 2, "created": 2, "already_existing": 0}
    r = client.post("/api/distribution/send-email", json={}); assert r.status_code == 200, r.text
    data = r.json()
    assert data["mail_mode"] == "mock" and data["mock_sent"] == 1
    assert data["sent"] == 0 and data["skipped"] == 1 and data["failed"] == 0
    verify = client.get("/api/distribution/verify").json()
    rows = {row["registration_id"]: row for row in verify["rows"]}
    assert rows["DIST-1"]["email_status"] == "mock_sent" and rows["DIST-1"]["has_qr_pass"]
    assert rows["DIST-2"]["email_status"] == "skipped"

def test_resend_records_history(client):
    tid = client.get("/api/teams").json()[0]["id"]
    r = client.post(f"/api/distribution/teams/{tid}/resend-email")
    assert r.status_code == 200 and r.json()["mock_sent"] == 1
    deliveries = client.get("/api/distribution/deliveries").json()
    dist1 = [d for d in deliveries if d["registration_id"] == "DIST-1" and d["channel"] == "email"]
    assert len(dist1) == 2 and all(d["status"] == "mock_sent" for d in dist1)

def test_whatsapp_link_normalizes_indian_number(client):
    tid = client.get("/api/teams").json()[0]["id"]
    r = client.post(f"/api/distribution/teams/{tid}/whatsapp-link")
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["phone"] == "919000000000"
    assert data["wa_link"].startswith("https://wa.me/919000000000?text=")
    assert "DIST-1" in data["message"]
    verify = client.get("/api/distribution/verify").json()
    row = next(x for x in verify["rows"] if x["registration_id"] == "DIST-1")
    assert row["whatsapp_status"] == "link_opened"

def test_whatsapp_missing_number_422(client):
    tid = client.get("/api/teams").json()[1]["id"]
    assert client.post(f"/api/distribution/teams/{tid}/whatsapp-link").status_code == 422

def test_bulk_zip_contains_passes_and_manifest(client):
    r = client.get("/api/distribution/bulk-download.zip")
    assert r.status_code == 200 and r.headers["content-type"] == "application/zip"
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        names = z.namelist()
        assert "DIST-1-entry-pass.png" in names and "DIST-1-entry-pass.pdf" in names
        assert "DIST-2-entry-pass.png" in names and "manifest.csv" in names
        assert z.read("DIST-1-entry-pass.png")[:8] == b"\x89PNG\r\n\x1a\n"
        assert b"DIST-1" in z.read("manifest.csv")

def test_volunteer_cannot_distribute(client):
    from tests.conftest import login_headers, seed_user
    seed_user("vol1", "volunteer")
    headers = login_headers(client, "vol1")
    assert client.get("/api/distribution/verify", headers=headers).status_code == 403
    assert client.post("/api/distribution/send-email", json={}, headers=headers).status_code == 403

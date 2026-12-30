import os
import tempfile

os.environ.setdefault(
    "DATABASE_URL", "sqlite:///" + tempfile.mktemp(suffix=".db")
)
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError

from app.database.session import Base, SessionLocal, engine
from app.main import app
import app.models as _models  # noqa
from app.models.qr_pass import QrPass


@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        from tests.conftest import admin_client
        yield admin_client(c)


@pytest.fixture(scope="module")
def team(client):
    r = client.post(
        "/api/teams",
        json={
            "registration_id": "TEAM001",
            "name": "Team One",
            "college": "College A",
            "participants": [
                {"name": "Leader One", "email": "leader@example.com",
                 "phone": "9999999999", "is_leader": True},
                {"name": "Member Two", "is_leader": False},
            ],
        },
    )
    assert r.status_code == 201, r.text
    return r.json()


def test_get_before_generate_404(client, team):
    assert client.get(f"/api/teams/{team['id']}/qr-pass").status_code == 404


def test_generate_creates_token_without_personal_data(client, team):
    r = client.post(f"/api/teams/{team['id']}/qr-pass")
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["is_active"] is True
    assert len(body["token"]) >= 32
    for personal in ("Team One", "Leader", "College A", "TEAM001", "9999999999"):
        assert personal not in body["token"]


def test_regenerate_returns_same_active_pass(client, team):
    first = client.get(f"/api/teams/{team['id']}/qr-pass").json()
    r = client.post(f"/api/teams/{team['id']}/qr-pass")
    assert r.status_code == 200
    assert r.json()["token"] == first["token"]
    db = SessionLocal()
    active = (
        db.query(QrPass)
        .filter_by(team_id=team["id"], is_active=True)
        .count()
    )
    assert active == 1
    db.close()


def test_database_blocks_second_active_pass(client, team):
    db = SessionLocal()
    db.add(QrPass(team_id=team["id"], token="another-token-value", is_active=True))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()
    db.close()


def test_lookup_returns_volunteer_view_without_contacts(client, team):
    token = client.get(f"/api/teams/{team['id']}/qr-pass").json()["token"]
    for raw in (token, f"GATEPASS:v1:{token}", f"HACKENTRY:v1:{token}"):  # new + legacy payloads
        r = client.get(f"/api/qr-lookup/{raw}")
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["team_name"] == "Team One"
        assert body["registration_id"] == "TEAM001"
        assert body["college"] == "College A"
        assert body["leader_name"] == "Leader One"
        assert body["member_count"] == 2
        assert body["pass_status"] == "active"
        assert [m["name"] for m in body["members"]] == ["Leader One", "Member Two"]
        assert all(m["entry_status"] == "not_entered" for m in body["members"])
        assert "phone" not in r.text and "email" not in r.text
        assert "9999999999" not in r.text


def test_invalid_token_404(client):
    r = client.get("/api/qr-lookup/not-a-real-token")
    assert r.status_code == 404
    assert r.json()["detail"] == "Invalid QR pass"


def test_png_download(client, team):
    r = client.get(f"/api/teams/{team['id']}/qr-pass.png")
    assert r.status_code == 200
    assert r.headers["content-type"] == "image/png"
    assert r.content[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(r.content) > 5000


def test_pdf_download(client, team):
    r = client.get(f"/api/teams/{team['id']}/qr-pass.pdf")
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/pdf"
    assert r.content[:4] == b"%PDF"
    assert len(r.content) > 2000


def test_unknown_team_404(client):
    assert client.post("/api/teams/99999/qr-pass").status_code == 404
    assert client.get("/api/teams/99999/qr-pass.png").status_code == 404


def test_team_list_includes_qr_pass(client, team):
    teams = client.get("/api/teams").json()
    mine = next(t for t in teams if t["id"] == team["id"])
    assert mine["qr_pass"] is not None
    assert mine["qr_pass"]["is_active"] is True

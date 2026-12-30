import pytest
from fastapi.testclient import TestClient
from app.database.session import Base, engine
from app.main import app
import app.models as _models  # noqa
from tests.conftest import login_headers, seed_user

@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine); Base.metadata.create_all(bind=engine)
    seed_user("admin", "admin", display="Admin One")
    seed_user("sup", "supervisor", display="Super Visor")
    seed_user("vol", "volunteer", display="Vol Unteer")
    with TestClient(app) as c: yield c

@pytest.fixture(scope="module")
def team(client):
    admin = login_headers(client, "admin")
    r = client.post("/api/teams", headers=admin, json={
        "registration_id": "COMMS001", "name": "Comms Team", "college": "College A",
        "participants": [{"name": "Lead", "is_leader": True}]})
    assert r.status_code == 201, r.text
    return r.json()

def test_announcement_rbac_read_flow(client):
    vol = login_headers(client, "vol"); sup = login_headers(client, "sup")
    admin = login_headers(client, "admin")
    # volunteer cannot post; no token 401
    assert client.post("/api/announcements", headers=vol,
        json={"title": "Hi", "body": "x"}).status_code == 403
    assert client.get("/api/announcements").status_code == 401
    r = client.post("/api/announcements", headers=sup, json={
        "title": "Gate 2 open", "body": "Send overflow teams to Gate 2.",
        "priority": "urgent"})
    assert r.status_code == 201, r.text
    aid = r.json()["id"]; assert r.json()["is_read"] is True  # author auto-read
    # volunteer sees it unread, banner data present
    lst = client.get("/api/announcements", headers=vol).json()
    assert lst["unread_count"] == 1
    assert lst["announcements"][0]["title"] == "Gate 2 open"
    assert lst["announcements"][0]["is_read"] is False
    assert lst["announcements"][0]["author_name"] == "Super Visor"
    # mark read idempotent
    assert client.post(f"/api/announcements/{aid}/read", headers=vol).status_code == 200
    assert client.post(f"/api/announcements/{aid}/read", headers=vol).status_code == 200
    lst = client.get("/api/announcements", headers=vol).json()
    assert lst["unread_count"] == 0 and lst["announcements"][0]["is_read"] is True
    assert client.post("/api/announcements/99999/read", headers=vol).status_code == 404
    # admin post too; blank rejected
    assert client.post("/api/announcements", headers=admin,
        json={"title": "  ", "body": "x"}).status_code == 422

def test_help_request_flow_rbac(client, team):
    vol = login_headers(client, "vol"); sup = login_headers(client, "sup")
    r = client.post("/api/help-requests", headers=vol, json={
        "category": "id_mismatch", "message": "Leader ID name differs, gate 1",
        "team_id": team["id"]})
    assert r.status_code == 201, r.text
    hid = r.json()["id"]
    assert r.json()["status"] == "open" and r.json()["team_name"] == "Comms Team"
    assert r.json()["requester_name"] == "Vol Unteer"
    # volunteer cannot list all or resolve; can see own
    assert client.get("/api/help-requests", headers=vol).status_code == 403
    assert client.post(f"/api/help-requests/{hid}/resolve", headers=vol,
        json={}).status_code == 403
    mine = client.get("/api/help-requests/mine", headers=vol).json()
    assert [h["id"] for h in mine] == [hid]
    # supervisor sees open alert, resolves; resolve again is harmless
    open_list = client.get("/api/help-requests?status=open", headers=sup).json()
    assert [h["id"] for h in open_list] == [hid]
    r = client.post(f"/api/help-requests/{hid}/resolve", headers=sup,
        json={"resolution_note": "Verified with college ID, admitted"})
    assert r.status_code == 200 and r.json()["status"] == "resolved"
    assert r.json()["resolved_by_name"] == "Super Visor"
    assert client.get("/api/help-requests?status=open", headers=sup).json() == []
    assert len(client.get("/api/help-requests?status=all", headers=sup).json()) == 1
    # bad category / bad team rejected
    assert client.post("/api/help-requests", headers=vol, json={
        "category": "spam", "message": "hello there"}).status_code == 422
    assert client.post("/api/help-requests", headers=vol, json={
        "category": "other", "message": "hello there", "team_id": 99999}).status_code == 404

def test_team_note_admin_only_shown_on_lookup(client, team):
    admin = login_headers(client, "admin"); vol = login_headers(client, "vol")
    sup = login_headers(client, "sup")
    assert client.put(f"/api/teams/{team['id']}/note", headers=vol,
        json={"admin_note": "x"}).status_code == 403
    assert client.put(f"/api/teams/{team['id']}/note", headers=sup,
        json={"admin_note": "x"}).status_code == 403
    r = client.put(f"/api/teams/{team['id']}/note", headers=admin,
        json={"admin_note": "Check leader ID carefully - name spelling differs"})
    assert r.status_code == 200, r.text
    token = client.post(f"/api/teams/{team['id']}/qr-pass", headers=admin).json()["token"]
    look = client.get(f"/api/qr-lookup/{token}", headers=vol)
    assert look.status_code == 200
    assert look.json()["admin_note"] == "Check leader ID carefully - name spelling differs"
    # note also visible to admin in team list; clearing works
    teams = client.get("/api/teams", headers=admin).json()
    assert teams[0]["admin_note"].startswith("Check leader")
    client.put(f"/api/teams/{team['id']}/note", headers=admin, json={"admin_note": ""})
    assert client.get(f"/api/qr-lookup/{token}", headers=vol).json()["admin_note"] == ""

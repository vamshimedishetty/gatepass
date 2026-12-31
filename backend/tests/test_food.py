import io, os, tempfile, threading, zipfile
from datetime import datetime, timedelta, timezone
os.environ.setdefault("DATABASE_URL", "sqlite:///" + tempfile.mktemp(suffix=".db"))
os.environ["MAIL_MODE"] = "mock"
import pytest
from fastapi.testclient import TestClient
from app.database.session import Base, SessionLocal, engine
from app.main import app
import app.models as _models  # noqa

@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine); Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        from tests.conftest import admin_client, login_headers, seed_user
        admin_client(c)
        seed_user("vol1", "volunteer", display="Vol One")
        seed_user("sup1", "supervisor", display="Sup One")
        c.vol_headers = login_headers(c, "vol1")
        c.sup_headers = login_headers(c, "sup1")
        yield c

def make_team(client, reg, email="leader@example.com", phone="9000000000"):
    r = client.post("/api/teams", json={
        "registration_id": reg, "name": f"Team {reg}", "college": "College A",
        "participants": [{"name": "Leader One", "email": email, "phone": phone, "is_leader": True},
                         {"name": "Member Two", "is_leader": False}]})
    assert r.status_code == 201, r.text
    return r.json()["id"]

def enter_member(client, team_id, participant_index=0):
    # generate entry pass, lookup token via DB, confirm entry
    client.post(f"/api/teams/{team_id}/qr-pass")
    from app.models.qr_pass import QrPass
    from sqlalchemy import select
    db = SessionLocal()
    token = db.scalar(select(QrPass.token).where(QrPass.team_id == team_id, QrPass.is_active.is_(True)))
    from app.models.team import Participant
    pid = db.scalars(select(Participant.id).where(Participant.team_id == team_id)
                     .order_by(Participant.id)).all()[participant_index]
    db.close()
    r = client.post("/api/attendance/confirm", json={"token": token, "participant_ids": [pid]})
    assert r.status_code == 200, r.text
    return pid

def food_token(participant_id):
    from app.models.food import FoodPass
    from sqlalchemy import select
    db = SessionLocal()
    t = db.scalar(select(FoodPass.token).where(FoodPass.participant_id == participant_id,
                                               FoodPass.is_active.is_(True)))
    db.close(); return t

def meal_payload(name, start_off_h, end_off_h, only_entered=True):
    now = datetime.now(timezone.utc)
    return {"name": name, "starts_at": (now + timedelta(hours=start_off_h)).isoformat(),
            "ends_at": (now + timedelta(hours=end_off_h)).isoformat(),
            "only_entered": only_entered}

def test_manual_meals_and_overlap_blocked(client):
    make_team(client, "FOOD-1")
    # Meal sessions are manual only; there is no default-seeding endpoint.
    r = client.post("/api/food/meals/seed-defaults", json={"day": "2027-03-10"})
    assert r.status_code in (404, 405), r.text
    manual_meals = [
        ("Lunch Day 1", "2027-03-10T06:30:00+00:00", "2027-03-10T09:30:00+00:00"),
        ("Dinner", "2027-03-10T13:30:00+00:00", "2027-03-10T16:30:00+00:00"),
        ("Breakfast", "2027-03-11T01:30:00+00:00", "2027-03-11T04:30:00+00:00"),
        ("Lunch Day 2", "2027-03-11T06:30:00+00:00", "2027-03-11T09:30:00+00:00"),
    ]
    for name, starts_at, ends_at in manual_meals:
        r = client.post("/api/food/meals", json={
            "name": name, "starts_at": starts_at, "ends_at": ends_at,
            "only_entered": True})
        assert r.status_code == 201, r.text
    # overlapping active meal rejected
    r = client.post("/api/food/meals", json={
        "name": "Extra Lunch", "starts_at": "2027-03-10T08:00:00+00:00",
        "ends_at": "2027-03-10T10:00:00+00:00", "only_entered": True})
    assert r.status_code == 422 and "Overlaps" in r.json()["detail"]
    meals = client.get("/api/food/meals").json()
    assert [m["name"] for m in meals] == [m[0] for m in manual_meals]
    assert "IST" in meals[0]["starts_at_ist"]

def test_auto_redeem_current_meal_duplicate_and_remaining(client):
    tid = client.get("/api/teams").json()[0]["id"]
    pid = enter_member(client, tid, 0)
    r = client.post("/api/food/passes/bulk-generate"); assert r.status_code == 200
    assert r.json()["total_participants"] == 2
    # open a meal around now (manual meals are in 2027, no clash)
    r = client.post("/api/food/meals", json=meal_payload("Test Lunch", -1, 1))
    assert r.status_code == 201, r.text
    meal_id = r.json()["id"]; assert r.json()["status"] == "open"
    token = "GATEPASS-FOOD:v1:" + food_token(pid)
    # volunteer scans -> auto redeem, no tick
    r = client.post("/api/food/redeem", json={"token": token}, headers=client.vol_headers)
    assert r.status_code == 200, r.text
    d = r.json(); assert d["status"] == "redeemed" and d["meal_name"] == "Test Lunch"
    assert d["participant_name"] == "Leader One" and "Test Lunch" not in d["remaining_meals"]
    assert "Breakfast" in d["remaining_meals"]
    # duplicate scan blocked
    r = client.post("/api/food/redeem", json={"token": token}, headers=client.vol_headers)
    assert r.json()["status"] == "already_redeemed"
    # stats count
    stats = client.get("/api/food/stats").json()
    assert stats["open_meal"] == "Test Lunch" and stats["total_redeemed"] == 1
    # deactivate test meal for later tests
    r = client.patch(f"/api/food/meals/{meal_id}", json={"is_active": False})
    assert r.status_code == 200 and r.json()["status"] == "inactive"

def test_not_entered_not_eligible_and_toggle(client):
    tid = client.get("/api/teams").json()[0]["id"]
    from app.models.team import Participant
    from sqlalchemy import select
    db = SessionLocal()
    pid2 = db.scalars(select(Participant.id).where(Participant.team_id == tid)
                      .order_by(Participant.id)).all()[1]
    db.close()
    r = client.post("/api/food/meals", json=meal_payload("Test Dinner", -1, 1, only_entered=True))
    meal_id = r.json()["id"]
    token = food_token(pid2)
    r = client.post("/api/food/redeem", json={"token": token}, headers=client.vol_headers)
    assert r.json()["status"] == "not_eligible"
    # toggle eligibility off -> redeem works
    client.patch(f"/api/food/meals/{meal_id}", json={"only_entered": False})
    r = client.post("/api/food/redeem", json={"token": token}, headers=client.vol_headers)
    assert r.json()["status"] == "redeemed"
    client.patch(f"/api/food/meals/{meal_id}", json={"is_active": False})

def test_no_session_and_supervisor_override(client):
    tid = client.get("/api/teams").json()[0]["id"]
    from app.models.team import Participant
    from sqlalchemy import select
    db = SessionLocal()
    pid = db.scalars(select(Participant.id).where(Participant.team_id == tid)
                     .order_by(Participant.id)).all()[0]
    db.close()
    token = food_token(pid)
    r = client.post("/api/food/redeem", json={"token": token}, headers=client.vol_headers)
    assert r.json()["status"] == "no_session"  # manual meals are future, test meals off
    breakfast = [m for m in client.get("/api/food/meals").json() if m["name"] == "Breakfast"][0]
    # volunteer cannot override
    r = client.post("/api/food/override", headers=client.vol_headers, json={
        "token": token, "meal_session_id": breakfast["id"], "reason": "arrived late"})
    assert r.status_code == 403
    # supervisor override with reason works outside window, audit-logged
    r = client.post("/api/food/override", headers=client.sup_headers, json={
        "token": token, "meal_session_id": breakfast["id"], "reason": "arrived late, ID verified"})
    assert r.status_code == 200 and r.json()["status"] == "redeemed" and r.json()["is_override"]
    # duplicate override still blocked
    r = client.post("/api/food/override", headers=client.sup_headers, json={
        "token": token, "meal_session_id": breakfast["id"], "reason": "again"})
    assert r.json()["status"] == "already_redeemed"
    audit = client.get("/api/audit?search=food.override").json()
    assert any("arrived late" in a["details"] for a in audit)
    # invalid token
    r = client.post("/api/food/redeem", json={"token": "GATEPASS-FOOD:v1:nope"},
                    headers=client.vol_headers)
    assert r.json()["status"] == "invalid"
    # entry QR token is not a food pass
    r = client.post("/api/food/redeem", json={"token": "GATEPASS:v1:nope"},
                    headers=client.vol_headers)
    assert r.json()["status"] == "invalid"

def test_concurrent_redeem_only_once(client):
    tid = make_team(client, "FOOD-2", email="leader2@example.com")
    pid = enter_member(client, tid, 0)
    client.post("/api/food/passes/bulk-generate")
    r = client.post("/api/food/meals", json=meal_payload("Race Meal", -1, 1))
    meal_id = r.json()["id"]
    token = food_token(pid)
    results = []
    def scan():
        with TestClient(app) as c:
            resp = c.post("/api/food/redeem", json={"token": token}, headers=client.vol_headers)
            results.append(resp.json()["status"])
    threads = [threading.Thread(target=scan) for _ in range(4)]
    [t.start() for t in threads]; [t.join() for t in threads]
    assert results.count("redeemed") == 1, results
    assert results.count("already_redeemed") == 3, results
    client.patch(f"/api/food/meals/{meal_id}", json={"is_active": False})

def test_rbac_and_distribution(client):
    # volunteer cannot manage meals / distribution / stats
    assert client.post("/api/food/meals", json=meal_payload("X Meal", 5, 6),
                       headers=client.vol_headers).status_code == 403
    assert client.post("/api/food/distribution/send-email", json={},
                       headers=client.vol_headers).status_code == 403
    assert client.get("/api/food/stats", headers=client.vol_headers).status_code == 403
    assert client.get("/api/food/meals", headers=client.vol_headers).status_code == 200
    # no token
    with TestClient(app) as anon:
        assert anon.post("/api/food/redeem", json={"token": "whatever123"}).status_code == 401
    # bulk mock email to leaders with member passes attached (rendered)
    r = client.post("/api/food/distribution/send-email", json={})
    assert r.status_code == 200, r.text
    assert r.json()["mock_sent"] == 2 and r.json()["failed"] == 0
    # entry distribution status untouched by food sends
    verify = client.get("/api/distribution/verify").json()
    assert all(row["email_status"] is None for row in verify["rows"])
    # whatsapp link
    tid = client.get("/api/teams").json()[0]["id"]
    r = client.post(f"/api/food/distribution/teams/{tid}/whatsapp-link")
    assert r.status_code == 200 and r.json()["wa_link"].startswith("https://wa.me/91")
    assert "Food passes" in r.json()["message"]
    # team food PDF + bulk zip
    r = client.get(f"/api/food/teams/{tid}/food-passes.pdf")
    assert r.status_code == 200 and r.content[:4] == b"%PDF"
    r = client.get("/api/food/distribution/bulk-download.zip")
    assert r.status_code == 200
    names = zipfile.ZipFile(io.BytesIO(r.content)).namelist()
    assert "FOOD-1-food-passes.pdf" in names and "manifest.csv" in names
    # member PNG
    from app.models.team import Participant
    from sqlalchemy import select
    db = SessionLocal(); pid = db.scalar(select(Participant.id)); db.close()
    r = client.get(f"/api/food/participants/{pid}/food-pass.png")
    assert r.status_code == 200 and r.content[:4] == b"\x89PNG"

def test_delete_meal_admin_only_and_history_preserved(client):
    # sample meal with no redemptions, far future so nothing overlaps
    r = client.post("/api/food/meals", json={
        "name": "Sample Meal", "starts_at": "2028-03-10T06:30:00+00:00",
        "ends_at": "2028-03-10T09:30:00+00:00", "only_entered": True})
    assert r.status_code == 201, r.text
    sample_id = r.json()["id"]
    # volunteer + supervisor cannot delete; anonymous gets 401
    assert client.delete(f"/api/food/meals/{sample_id}",
                         headers=client.vol_headers).status_code == 403
    assert client.delete(f"/api/food/meals/{sample_id}",
                         headers=client.sup_headers).status_code == 403
    with TestClient(app) as anon:
        assert anon.delete(f"/api/food/meals/{sample_id}").status_code == 401
    # meal with redemptions (Test Lunch) is blocked, history preserved
    lunch = [m for m in client.get("/api/food/meals").json()
             if m["name"] == "Test Lunch"][0]
    assert lunch["redeemed_count"] >= 1
    r = client.delete(f"/api/food/meals/{lunch['id']}")
    assert r.status_code == 409 and "cannot be deleted" in r.json()["detail"]
    assert any(m["id"] == lunch["id"] for m in client.get("/api/food/meals").json())
    # admin deletes the unredeemed sample meal; audit-logged; then 404
    r = client.delete(f"/api/food/meals/{sample_id}")
    assert r.status_code == 200 and r.json() == {
        "deleted": True, "meal_id": sample_id, "name": "Sample Meal"}
    assert not any(m["id"] == sample_id for m in client.get("/api/food/meals").json())
    assert client.delete(f"/api/food/meals/{sample_id}").status_code == 404
    audit = client.get("/api/audit?search=food.meal_delete").json()
    assert any("Sample Meal" in a["entity"] for a in audit)

import os
import tempfile
import threading

os.environ.setdefault("DATABASE_URL", "sqlite:///" + tempfile.mktemp(suffix=".db"))
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError

from app.database.session import Base, SessionLocal, engine
from app.main import app
import app.models as _models  # noqa
from app.models.attendance import AttendanceRecord


@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        from tests.conftest import admin_client
        yield admin_client(c)


def make_team(client, reg, names):
    r = client.post("/api/teams", json={
        "registration_id": reg, "name": f"Team {reg}", "college": "College A",
        "participants": [
            {"name": n, "is_leader": i == 0} for i, n in enumerate(names)
        ],
    })
    assert r.status_code == 201, r.text
    team = r.json()
    token = client.post(f"/api/teams/{team['id']}/qr-pass").json()["token"]
    return team, token


@pytest.fixture(scope="module")
def alpha(client):
    return make_team(client, "ATT001", ["Asha", "Bala", "Chet", "Divya"])


def confirm(client, token, ids, volunteer="Vol One"):
    return client.post("/api/attendance/confirm", json={
        "token": token, "participant_ids": ids, "volunteer_name": volunteer,
    })


def test_partial_entry_then_late_arrival_same_qr(client, alpha):
    team, token = alpha
    ids = [p["id"] for p in team["participants"]]
    r = confirm(client, token, ids[:3])
    assert r.status_code == 200, r.text
    body = r.json()
    assert [a["name"] for a in body["admitted"]] == ["Asha", "Bala", "Chet"]
    assert body["already_entered"] == []
    assert body["checked_in_count"] == 3 and body["member_count"] == 4
    assert all(a["checked_in_at_ist"].endswith("IST") for a in body["admitted"])

    lookup = client.get(f"/api/qr-lookup/{token}").json()
    assert [m["entry_status"] for m in lookup["members"]] == [
        "entered", "entered", "entered", "not_entered"]
    assert lookup["checked_in_count"] == 3

    # Fourth member arrives later; rescan admits only her.
    r2 = confirm(client, token, [ids[3]], volunteer="Vol Two")
    assert [a["name"] for a in r2.json()["admitted"]] == ["Divya"]
    assert r2.json()["checked_in_count"] == 4


def test_duplicate_confirm_admits_nobody_twice(client, alpha):
    team, token = alpha
    ids = [p["id"] for p in team["participants"]]
    r = confirm(client, token, ids)
    assert r.status_code == 200
    assert r.json()["admitted"] == []
    assert len(r.json()["already_entered"]) == 4
    db = SessionLocal()
    assert db.query(AttendanceRecord).filter_by(team_id=team["id"]).count() == 4
    db.close()


def test_database_blocks_second_record_for_same_participant(client, alpha):
    team, _ = alpha
    db = SessionLocal()
    db.add(AttendanceRecord(participant_id=team["participants"][0]["id"],
                            team_id=team["id"], volunteer_name="Sneaky"))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback(); db.close()


def test_invalid_token_and_foreign_member_rejected(client, alpha):
    team, token = alpha
    other, _ = make_team(client, "ATT002", ["Esha", "Farhan"])
    assert confirm(client, "bogus-token", [team["participants"][0]["id"]]).status_code == 404
    r = confirm(client, token, [other["participants"][0]["id"]])
    assert r.status_code == 422
    assert confirm(client, token, []).status_code == 422
    # M8: typed volunteer_name is ignored, identity comes from login
    r = confirm(client, token, [team["participants"][0]["id"]], volunteer="  ")
    assert r.status_code == 200  # already entered earlier; typed name ignored


def test_concurrent_confirms_no_duplicates(client):
    team, token = make_team(client, "ATT003", ["Gita", "Hari", "Ira"])
    ids = [p["id"] for p in team["participants"]]
    results, errors = [], []

    def worker(volunteer):
        try:
            with TestClient(app) as c:
                c.headers.update(client.headers)
                r = confirm(c, token, ids, volunteer=volunteer)
                results.append(r)
        except Exception as exc:  # pragma: no cover
            errors.append(exc)

    threads = [threading.Thread(target=worker, args=(f"Vol {i}",))
               for i in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)
    assert not errors
    assert all(r.status_code == 200 for r in results), [r.text for r in results]
    total_admitted = sum(len(r.json()["admitted"]) for r in results)
    assert total_admitted == 3  # each member admitted exactly once overall
    db = SessionLocal()
    assert db.query(AttendanceRecord).filter_by(team_id=team["id"]).count() == 3
    db.close()


def test_dashboard_stats_and_filters(client):
    # State: ATT001 4/4 full, ATT002 0/2 not arrived, ATT003 3/3 full.
    partial, ptoken = make_team(client, "ATT004", ["Jai", "Kia"])
    confirm(client, ptoken, [partial["participants"][0]["id"]])
    stats = client.get("/api/dashboard/stats").json()
    assert stats["total_teams"] == 4
    assert stats["total_participants"] == 11
    assert stats["passes_generated"] == 4
    assert stats["checked_in"] == 8
    assert stats["yet_to_arrive"] == 3
    assert stats["partial_teams"] == 1
    assert stats["fully_checked_in_teams"] == 2
    assert stats["not_arrived_teams"] == 1
    assert len(stats["recent_activity"]) == 8
    assert stats["recent_activity"][0]["checked_in_at_ist"].endswith("IST")

    partials = client.get("/api/dashboard/teams?status=partial").json()
    assert [t["registration_id"] for t in partials] == ["ATT004"]
    assert partials[0]["checked_in_count"] == 1
    found = client.get("/api/dashboard/teams?search=ATT002").json()
    assert len(found) == 1 and found[0]["status"] == "not_arrived"
    assert client.get("/api/dashboard/teams?status=bogus").status_code == 422


def test_attendance_list_search(client):
    rows = client.get("/api/attendance").json()
    assert len(rows) == 8
    assert all(r["checked_in_at_ist"].endswith("IST") for r in rows)
    hits = client.get("/api/attendance?search=Asha").json()
    assert len(hits) == 1 and hits[0]["team_name"] == "Team ATT001"

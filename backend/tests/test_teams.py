import os, tempfile
os.environ.setdefault("DATABASE_URL","sqlite:///"+tempfile.mktemp(suffix=".db"))
import pytest
from fastapi.testclient import TestClient
from app.database.session import Base, engine, SessionLocal
from app.main import app
import app.models as _models  # noqa
@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine); Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        from tests.conftest import admin_client
        yield admin_client(c)
def payload(n,reg,leaders=1):
    return {"registration_id":reg,"name":f"Team {reg}","college":"College A",
      "participants":[{"name":f"Member {i+1}","is_leader":i<leaders} for i in range(n)]}
@pytest.mark.parametrize("n",[1,2,3,4])
def test_team_sizes_ok(client,n):
    r=client.post("/api/teams",json=payload(n,f"REG-{n}")); assert r.status_code==201,r.text
    assert len(r.json()["participants"])==n
def test_five_rejected(client):
    assert client.post("/api/teams",json=payload(5,"REG-5")).status_code==422
def test_no_leader_rejected(client):
    assert client.post("/api/teams",json=payload(2,"REG-NL",leaders=0)).status_code==422
def test_two_leaders_rejected(client):
    assert client.post("/api/teams",json=payload(3,"REG-TL",leaders=2)).status_code==422
def test_list_detail_persistence(client):
    teams=client.get("/api/teams").json(); assert len(teams)==4
    tid=teams[0]["id"]; detail=client.get(f"/api/teams/{tid}").json()
    assert detail["registration_id"]=="REG-1"
    db=SessionLocal(); from app.models.team import Team
    assert db.query(Team).count()==4; db.close()
def test_duplicate_registration(client):
    assert client.post("/api/teams",json=payload(1,"REG-1")).status_code==409

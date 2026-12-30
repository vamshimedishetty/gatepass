import pytest
from fastapi.testclient import TestClient
from app.database.session import Base, engine
from app.main import app
import app.models as _models  # noqa
from tests.conftest import admin_client, login_headers, seed_user

@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine); Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield admin_client(c)

def make_team(c, reg="M9-1", members=3):
    ps=[{"name":"Lead","email":"l@x.in","is_leader":True}]+[
        {"name":f"Mem{i}","is_leader":False} for i in range(2,members+1)]
    r=c.post("/api/teams",json={"registration_id":reg,"name":"Nine","college":"College A","participants":ps})
    assert r.status_code==201,r.text
    return r.json()

def token_of(c,tid):
    r=c.post(f"/api/teams/{tid}/qr-pass"); assert r.status_code in (200,201),r.text
    return r.json()["token"]

def enter(c,token,ids):
    r=c.post("/api/attendance/confirm",json={"token":token,"participant_ids":ids})
    assert r.status_code==200,r.text; return r.json()

def test_exit_reentry_occupancy_and_history(client):
    t=make_team(client); tok=token_of(client,t["id"])
    ids=[p["id"] for p in t["participants"]]
    enter(client,tok,ids[:2])
    r=client.post("/api/movement",json={"token":tok,"participant_ids":[ids[0],ids[2]],"action":"exit"})
    assert r.status_code==200 and r.json()["moved"]==["Lead"] and len(r.json()["skipped"])==1
    assert r.json()["lookup"]["inside_count"]==1
    # exit again skipped, not duplicated
    r=client.post("/api/movement",json={"token":tok,"participant_ids":[ids[0]],"action":"exit"})
    assert r.json()["moved"]==[]
    stats=client.get("/api/dashboard/stats").json()
    assert stats["currently_inside"]==1 and stats["currently_outside"]==1 and stats["exit_count"]==1
    r=client.post("/api/movement",json={"token":tok,"participant_ids":[ids[0]],"action":"reentry"})
    assert r.json()["moved"]==["Lead"] and r.json()["lookup"]["inside_count"]==2
    hist=client.get("/api/movement/history").json()
    assert [h["event_type"] for h in hist]==["reentry","exit"]
    # first attendance still unique: confirm again admits nobody new
    out=enter(client,tok,[ids[0]])
    assert out["admitted"]==[] and len(out["already_entered"])==1

def test_reentry_toggle_and_time_window(client):
    t=make_team(client,"M9-2",2); tok=token_of(client,t["id"])
    ids=[p["id"] for p in t["participants"]]
    enter(client,tok,ids)
    client.post("/api/movement",json={"token":tok,"participant_ids":[ids[0]],"action":"exit"})
    r=client.put("/api/settings/entry-rules",json={"reentry_enabled":False})
    assert r.status_code==200
    r=client.post("/api/movement",json={"token":tok,"participant_ids":[ids[0]],"action":"reentry"})
    assert r.status_code==403
    # window in the past (IST) blocks too
    client.put("/api/settings/entry-rules",json={"reentry_enabled":True,"reentry_start":"00:00","reentry_end":"00:01"})
    r=client.post("/api/movement",json={"token":tok,"participant_ids":[ids[0]],"action":"reentry"})
    assert r.status_code==403
    client.put("/api/settings/entry-rules",json={"reentry_enabled":True})
    r=client.post("/api/movement",json={"token":tok,"participant_ids":[ids[0]],"action":"reentry"})
    assert r.status_code==200 and r.json()["moved"]==["Lead"]
    # bad window rejected
    assert client.put("/api/settings/entry-rules",
        json={"reentry_enabled":True,"reentry_start":"18:00","reentry_end":"09:00"}).status_code==422

def test_manual_admission_supervisor_reason_audit_duplicate(client):
    t=make_team(client,"M9-3",2); ids=[p["id"] for p in t["participants"]]
    seed_user("sup9","supervisor",display="Sup Nine")
    sup={"Authorization":login_headers(client,"sup9")["Authorization"]}
    seed_user("vol9","volunteer",display="Vol Nine")
    vol={"Authorization":login_headers(client,"vol9")["Authorization"]}
    # volunteer cannot manual admit or lookup
    assert client.post("/api/manual-admission",headers=vol,
        json={"team_id":t["id"],"participant_ids":ids,"reason":"lost pass"}).status_code==403
    assert client.get("/api/manual-lookup",headers=vol,params={"search":"Nine"}).status_code==403
    found=client.get("/api/manual-lookup",headers=sup,params={"search":"M9-3"}).json()
    assert found and found[0]["team_id"]==t["id"]
    assert "email" not in str(found)
    # reason required
    assert client.post("/api/manual-admission",headers=sup,
        json={"team_id":t["id"],"participant_ids":ids,"reason":""}).status_code==422
    r=client.post("/api/manual-admission",headers=sup,
        json={"team_id":t["id"],"participant_ids":ids,"reason":"QR screenshot not opening, ID verified"})
    assert r.status_code==200 and len(r.json()["admitted"])==2
    r=client.post("/api/manual-admission",headers=sup,
        json={"team_id":t["id"],"participant_ids":ids,"reason":"again"})
    assert r.json()["admitted"]==[] and len(r.json()["already_entered"])==2
    audit=client.get("/api/audit",headers=sup,params={"search":"manual_admission"}).json()
    assert audit and audit[0]["actor_name"]=="Sup Nine" and any("ID verified" in a["details"] for a in audit)
    assert client.get("/api/audit",headers=vol).status_code==403

def test_team_edit_members_leader_cancel_delete(client):
    t=make_team(client,"M9-4",2); ids=[p["id"] for p in t["participants"]]
    r=client.patch(f"/api/teams/{t['id']}",json={"name":"Nine X","college":"College A North"})
    assert r.json()["name"]=="Nine X"
    r=client.post(f"/api/teams/{t['id']}/participants",json={"name":"Mem3"})
    assert len(r.json()["participants"])==3
    mem3=r.json()["participants"][-1]["id"]
    r=client.patch(f"/api/teams/{t['id']}/participants/{mem3}",json={"phone":"999"})
    assert r.json()["participants"][-1]["phone"]=="999"
    # leader cannot be removed before replace
    assert client.delete(f"/api/teams/{t['id']}/participants/{ids[0]}").status_code==422
    r=client.post(f"/api/teams/{t['id']}/leader",json={"participant_id":ids[1]})
    leaders=[p for p in r.json()["participants"] if p["is_leader"]]
    assert len(leaders)==1 and leaders[0]["id"]==ids[1]
    r=client.delete(f"/api/teams/{t['id']}/participants/{ids[0]}")
    assert len(r.json()["participants"])==2
    # fill to 4 then 5th blocked
    client.post(f"/api/teams/{t['id']}/participants",json={"name":"A"})
    client.post(f"/api/teams/{t['id']}/participants",json={"name":"B"})
    assert client.post(f"/api/teams/{t['id']}/participants",json={"name":"C"}).status_code==422
    # cancel blocks QR lookup + manual admission
    tok=token_of(client,t["id"])
    r=client.post(f"/api/teams/{t['id']}/cancel"); assert r.json()["status"]=="cancelled"
    assert client.get(f"/api/qr-lookup/{tok}").status_code==404
    assert client.post("/api/manual-admission",
        json={"team_id":t["id"],"participant_ids":[ids[1]],"reason":"test"}).status_code==403
    client.post(f"/api/teams/{t['id']}/reactivate")
    # delete
    assert client.delete(f"/api/teams/{t['id']}").status_code==200
    assert client.get(f"/api/teams/{t['id']}").status_code==404

def test_qr_revoke_reissue_old_invalid(client):
    t=make_team(client,"M9-5",1); old=token_of(client,t["id"])
    assert client.get(f"/api/qr-lookup/{old}").status_code==200
    r=client.post(f"/api/teams/{t['id']}/qr-pass/reissue")
    assert r.status_code==201 and r.json()["token"]!=old
    new=r.json()["token"]
    assert client.get(f"/api/qr-lookup/{old}").status_code==404
    assert client.get(f"/api/qr-lookup/{new}").status_code==200
    assert client.post(f"/api/teams/{t['id']}/qr-pass/revoke").status_code==200
    assert client.get(f"/api/qr-lookup/{new}").status_code==404
    actions=[a["action"] for a in client.get("/api/audit").json()]
    assert "qr.reissue" in actions and "qr.revoke" in actions

def test_rbac_settings_and_movement(client):
    seed_user("vol9b","volunteer",display="Vol B")
    vol={"Authorization":login_headers(client,"vol9b")["Authorization"]}
    assert client.put("/api/settings/entry-rules",headers=vol,
                      json={"reentry_enabled":True}).status_code==403
    assert client.get("/api/settings/entry-rules",headers=vol).status_code==200
    assert client.get("/api/movement/history",headers=vol).status_code==403
    client.headers.pop("Authorization",None)
    assert client.get("/api/audit").status_code==401

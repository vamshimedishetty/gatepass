import pytest
from fastapi.testclient import TestClient
from app.database.session import Base, engine
from app.main import app
import app.models as _models  # noqa
from tests.conftest import login_headers, seed_user

@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine); Base.metadata.create_all(bind=engine)
    seed_user("admin","admin",display="Admin One")
    seed_user("sup","supervisor",display="Super Visor")
    seed_user("vol","volunteer",display="Vol Unteer")
    with TestClient(app) as c: yield c

def test_wrong_password_and_no_token(client):
    assert client.post("/api/auth/login",json={"username":"admin","password":"wrong-password"}).status_code==401
    assert client.get("/api/teams").status_code==401
    assert client.get("/api/qr-lookup/whatever").status_code==401
    assert client.get("/api/dashboard/stats").status_code==401

def test_admin_creates_volunteer_and_roles(client):
    admin=login_headers(client,"admin")
    me=client.get("/api/auth/me",headers=admin); assert me.json()["role"]=="admin"
    r=client.post("/api/users",headers=admin,json={"username":"vol2","display_name":"Vol Two","password":"volunteer-pass-1","role":"volunteer"})
    assert r.status_code==201,r.text
    assert client.post("/api/users",headers=admin,json={"username":"vol2","display_name":"Dup","password":"volunteer-pass-1","role":"volunteer"}).status_code==409
    vol=login_headers(client,"vol2","volunteer-pass-1")
    # volunteer denied admin/supervisor areas
    assert client.get("/api/teams",headers=vol).status_code==403
    assert client.get("/api/dashboard/stats",headers=vol).status_code==403
    assert client.post("/api/users",headers=vol,json={"username":"x1","display_name":"X","password":"password-123","role":"volunteer"}).status_code==403
    # supervisor: dashboard yes, teams/import no
    sup=login_headers(client,"sup")
    assert client.get("/api/dashboard/stats",headers=sup).status_code==200
    assert client.get("/api/teams",headers=sup).status_code==403

def test_volunteer_lookup_confirm_identity(client):
    admin=login_headers(client,"admin")
    team=client.post("/api/teams",headers=admin,json={"registration_id":"AUTH001","name":"Auth Team","college":"College A","participants":[{"name":"Lead","is_leader":True},{"name":"Mate","is_leader":False}]}).json()
    token=client.post(f"/api/teams/{team['id']}/qr-pass",headers=admin).json()["token"]
    vol=login_headers(client,"vol")
    assert client.get(f"/api/qr-lookup/{token}",headers=vol).status_code==200
    pid=team["participants"][0]["id"]
    r=client.post("/api/attendance/confirm",headers=vol,json={"token":token,"participant_ids":[pid],"volunteer_name":"Fake Name"})
    assert r.status_code==200,r.text
    assert r.json()["admitted"][0]["volunteer_name"]=="Vol Unteer"
    from app.database.session import SessionLocal
    from app.models.attendance import AttendanceRecord
    db=SessionLocal(); rec=db.query(AttendanceRecord).one()
    assert rec.user_id is not None and rec.volunteer_name=="Vol Unteer"; db.close()

def test_deactivated_user_cannot_login(client):
    admin=login_headers(client,"admin")
    users=client.get("/api/users",headers=admin).json()
    vol2=[u for u in users if u["username"]=="vol2"][0]
    assert client.post(f"/api/users/{vol2['id']}/deactivate",headers=admin).status_code==200
    assert client.post("/api/auth/login",json={"username":"vol2","password":"volunteer-pass-1"}).status_code==401


def test_admin_user_deletion_rbac_self_and_last_admin(client):
    admin=login_headers(client,"admin")
    users=client.get("/api/users",headers=admin).json()
    by_name={u["username"]:u for u in users}
    # RBAC: no token, volunteer, and supervisor cannot delete anyone.
    assert client.delete(f"/api/users/{by_name['vol']['id']}").status_code==401
    vol=login_headers(client,"vol"); sup=login_headers(client,"sup")
    assert client.delete(f"/api/users/{by_name['sup']['id']}",headers=vol).status_code==403
    assert client.delete(f"/api/users/{by_name['vol']['id']}",headers=sup).status_code==403
    # Self-deletion is blocked.
    r=client.delete(f"/api/users/{by_name['admin']['id']}",headers=admin)
    assert r.status_code==422 and "yourself" in r.json()["detail"]
    # A second active admin can be deleted; afterwards the remaining sole
    # active admin is protected by the last-admin guard as well.
    r=client.post("/api/users",headers=admin,json={"username":"admin2","display_name":"Admin Two","password":"admin-pass-123","role":"admin"})
    assert r.status_code==201,r.text; admin2=r.json()
    assert client.delete(f"/api/users/{admin2['id']}",headers=admin).status_code==200
    from types import SimpleNamespace
    from fastapi import HTTPException
    from app.api.auth import delete_user
    from app.database.session import SessionLocal
    db=SessionLocal()
    try:
        try:
            delete_user(by_name["admin"]["id"],db=db,
                        admin=SimpleNamespace(id=999999,display_name="Other",role="admin"))
            raise AssertionError("last active admin deletion was allowed")
        except HTTPException as exc:
            assert exc.status_code==422 and "last active admin" in exc.detail
    finally:
        db.rollback(); db.close()
    assert client.delete("/api/users/999999",headers=admin).status_code==404

def test_user_deletion_preserves_anonymized_history(client):
    admin=login_headers(client,"admin")
    r=client.post("/api/users",headers=admin,json={"username":"histvol","display_name":"History Volunteer","password":"history-pass-1","role":"volunteer"})
    assert r.status_code==201,r.text; target=r.json()
    team=client.post("/api/teams",headers=admin,json={"registration_id":"DEL001","name":"Delete History Team","college":"College A","participants":[{"name":"Lead","is_leader":True}]}).json()
    pid=team["participants"][0]["id"]
    from app.database.session import SessionLocal
    from app.models.attendance import AttendanceRecord
    from app.models.comms import Announcement,AnnouncementRead,HelpRequest
    from app.models.distribution import PassDelivery
    from app.models.operations import AuditLog,EntryEvent
    db=SessionLocal()
    attendance=AttendanceRecord(participant_id=pid,team_id=team["id"],volunteer_name="History Volunteer",user_id=target["id"])
    movement=EntryEvent(participant_id=pid,team_id=team["id"],event_type="exit",user_id=target["id"],volunteer_name="History Volunteer")
    audit=AuditLog(actor_user_id=target["id"],actor_name="History Volunteer",actor_role="volunteer",action="test.history",entity="team:DEL001",details="kept")
    delivery=PassDelivery(team_id=team["id"],channel="email",recipient="lead@example.com",status="sent",actor_user_id=target["id"],actor_name="History Volunteer")
    announcement=Announcement(title="Kept announcement",body="Body",author_user_id=target["id"],author_name="History Volunteer",author_role="volunteer")
    help_req=HelpRequest(category="other",message="Kept help",team_id=team["id"],requester_user_id=target["id"],requester_name="History Volunteer",requester_role="volunteer",resolved_by_user_id=target["id"],resolved_by_name="History Volunteer",status="resolved")
    db.add_all([attendance,movement,audit,delivery,announcement,help_req]); db.flush()
    read=AnnouncementRead(announcement_id=announcement.id,user_id=target["id"]); db.add(read); db.commit()
    ids=(attendance.id,movement.id,audit.id,delivery.id,announcement.id,help_req.id,read.id); db.close()

    assert client.delete(f"/api/users/{target['id']}",headers=admin).status_code==200
    assert client.post("/api/auth/login",json={"username":"histvol","password":"history-pass-1"}).status_code==401
    assert all(u["id"]!=target["id"] for u in client.get("/api/users",headers=admin).json())
    db=SessionLocal()
    attendance=db.get(AttendanceRecord,ids[0]); movement=db.get(EntryEvent,ids[1])
    audit=db.get(AuditLog,ids[2]); delivery=db.get(PassDelivery,ids[3])
    announcement=db.get(Announcement,ids[4]); help_req=db.get(HelpRequest,ids[5])
    assert attendance and attendance.user_id is None and attendance.volunteer_name=="Deleted user"
    assert movement and movement.user_id is None and movement.volunteer_name=="Deleted user"
    assert audit and audit.actor_user_id is None and audit.actor_name=="Deleted user" and audit.details=="kept"
    assert delivery and delivery.actor_user_id is None and delivery.actor_name=="Deleted user"
    assert announcement and announcement.author_user_id is None and announcement.author_name=="Deleted user"
    assert help_req and help_req.requester_user_id is None and help_req.requester_name=="Deleted user"
    assert help_req.resolved_by_user_id is None and help_req.resolved_by_name=="Deleted user"
    assert db.get(AnnouncementRead,ids[6]) is None
    deletion=db.query(AuditLog).filter_by(action="user.delete",entity=f"user:{target['id']}").order_by(AuditLog.id.desc()).first()
    assert "History Volunteer" not in deletion.details and "histvol" not in deletion.details
    db.close()

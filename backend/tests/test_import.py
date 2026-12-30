import io
import json

import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook

from app.database.session import Base, engine
from app.main import app
import app.models as _models  # noqa


@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        from tests.conftest import admin_client
        yield admin_client(c)


def xlsx_bytes(headers, rows):
    wb = Workbook()
    ws = wb.active
    ws.append(headers)
    for r in rows:
        ws.append(r)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


TEAM_HEADERS = ["Registration ID", "Team Name", "College", "Leader Name",
                "Leader Email", "Leader Phone", "Member 2 Name", "Member 3 Name"]
TEAM_ROWS = [
    ["TEAM101", "Alpha", "College A", "Asha", "asha@example.com", "9000000001", "Bala", ""],
    ["TEAM102", "Beta", "College B", "Chetan", "chetan@example.com", "9000000002", "Divya", "Esha"],
]


def upload(client, path, name, data, **form):
    return client.post(path, files={"file": (name, data)}, data=form)


def test_preview_team_format_writes_nothing(client):
    data = xlsx_bytes(TEAM_HEADERS, TEAM_ROWS)
    r = upload(client, "/api/import/preview", "teams.xlsx", data)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["sheet_format"] == "team"
    assert body["mapping"]["leader_name"] == "Leader Name"
    assert len(body["valid_teams"]) == 2 and body["errors"] == []
    assert body["already_imported"] is False
    assert client.get("/api/teams").json() == []


def test_commit_team_format_and_duplicate_file_blocked(client):
    data = xlsx_bytes(TEAM_HEADERS, TEAM_ROWS)
    r = upload(client, "/api/import/commit", "teams.xlsx", data)
    assert r.status_code == 201, r.text
    assert r.json()["teams_created"] == 2
    assert r.json()["participants_created"] == 5
    again = upload(client, "/api/import/commit", "teams.xlsx", data)
    assert again.status_code == 409
    hist = client.get("/api/import/history").json()
    assert len(hist) == 1 and hist[0]["teams_created"] == 2


def test_participant_csv_format(client):
    csv_data = (
        "Registration ID,Team Name,College,Participant Name,Email,Phone,Is Leader\n"
        "TEAM201,Gamma,College A,Farhan,farhan@example.com,9000000003,yes\n"
        "TEAM201,Gamma,College A,Gita,gita@example.com,9000000004,no\n"
        "TEAM202,Delta,College C,Hari,hari@example.com,9000000005,leader\n"
    ).encode()
    r = upload(client, "/api/import/preview", "people.csv", csv_data)
    assert r.status_code == 200, r.text
    assert r.json()["sheet_format"] == "participant"
    assert len(r.json()["valid_teams"]) == 2
    r = upload(client, "/api/import/commit", "people.csv", csv_data)
    assert r.status_code == 201 and r.json()["teams_created"] == 2


def test_validation_errors_preview(client):
    rows = [
        ["TEAM301", "Big", "College A", "L1", "bad-email", "", "M2", "M3"],  # bad email
        ["TEAM301", "Dup", "College A", "L2", "l2@example.com", "", "", ""],  # dup reg
        ["", "NoReg", "College A", "L3", "l3@example.com", "", "", ""],       # missing reg
        ["TEAM302", "", "College A", "", "", "", "", ""],                       # missing team+leader
        ["TEAM101", "Existing", "College A", "L4", "l4@example.com", "", "", ""],  # already in DB
    ]
    data = xlsx_bytes(TEAM_HEADERS, rows)
    r = upload(client, "/api/import/preview", "bad.xlsx", data)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["valid_teams"] == []
    msgs = " | ".join(e["message"] for e in body["errors"])
    for needle in ["invalid email", "Duplicate registration ID",
                   "Missing registration ID", "Missing leader name",
                   "already exists"]:
        assert needle in msgs, msgs
    commit = upload(client, "/api/import/commit", "bad.xlsx", data)
    assert commit.status_code == 400  # nothing valid


def test_participant_size_and_leader_rules(client):
    lines = ["Registration ID,Team Name,College,Participant Name,Is Leader"]
    for i in range(5):  # 5 members, one leader -> size error
        lines.append(f"TEAM401,Big5,College A,Member{i+1},{'yes' if i == 0 else 'no'}")
    lines.append("TEAM402,NoLead,College A,Solo,no")          # no leader
    lines.append("TEAM403,TwoLead,College A,A,yes")
    lines.append("TEAM403,TwoLead,College A,B,yes")           # two leaders
    r = upload(client, "/api/import/preview", "rules.csv",
               ("\n".join(lines)).encode())
    body = r.json()
    assert body["valid_teams"] == []
    msgs = " | ".join(e["message"] for e in body["errors"])
    assert "exceeds maximum 4" in msgs
    assert "exactly one leader; found 0" in msgs
    assert "exactly one leader; found 2" in msgs


def test_manual_mapping(client):
    headers = ["Code", "Squad", "School", "Captain"]
    rows = [["TEAM501", "Manual", "College A", "Ira"]]
    data = xlsx_bytes(headers, rows)
    preview = upload(client, "/api/import/preview", "manual.xlsx", data,
                     sheet_format="team").json()
    assert preview["mapping"]["registration_id"] is None
    mapping = json.dumps({"registration_id": "Code", "team_name": "Squad",
                          "college": "School", "leader_name": "Captain"})
    r = upload(client, "/api/import/commit", "manual.xlsx", data,
               sheet_format="team", mapping=mapping)
    assert r.status_code == 201, r.text
    assert r.json()["teams_created"] == 1


def test_unsupported_and_empty_file(client):
    assert upload(client, "/api/import/preview", "x.txt", b"hi").status_code == 400
    assert upload(client, "/api/import/preview", "x.csv", b"").status_code == 400


def test_bulk_qr_idempotent(client):
    teams = client.get("/api/teams").json()
    assert len(teams) == 5  # 2 team-format + 2 participant + 1 manual
    r = client.post("/api/import/bulk-qr")
    assert r.status_code == 200, r.text
    assert r.json() == {"total_teams": 5, "created": 5, "already_existing": 0}
    r2 = client.post("/api/import/bulk-qr")
    assert r2.json() == {"total_teams": 5, "created": 0, "already_existing": 5}
    tokens = [t["qr_pass"]["token"] for t in client.get("/api/teams").json()]
    assert len(set(tokens)) == 5

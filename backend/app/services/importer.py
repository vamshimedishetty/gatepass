"""Excel/CSV import (Milestone 4).

Two sheet shapes are supported:
- "team": one row per team, leader + member2..member4 columns.
- "participant": one row per participant, rows grouped by registration ID,
  a leader flag column marks the leader.

Flow is preview-first: parse + suggest column mapping + validate without
writing anything, then commit re-parses the same file and imports only the
valid teams. The exact same file (by SHA-256 hash) cannot be imported twice.
"""
import csv
import hashlib
import io
import re

from openpyxl import load_workbook

# Fields the importer understands, per sheet format.
TEAM_FIELDS = [
    "registration_id", "team_name", "college",
    "leader_name", "leader_email", "leader_phone",
    "member2_name", "member2_email", "member2_phone",
    "member3_name", "member3_email", "member3_phone",
    "member4_name", "member4_email", "member4_phone",
]
PARTICIPANT_FIELDS = [
    "registration_id", "team_name", "college",
    "participant_name", "email", "phone", "is_leader",
]
REQUIRED = {
    "team": ["registration_id", "team_name", "college", "leader_name"],
    "participant": ["registration_id", "team_name", "college", "participant_name"],
}

_ALIASES = {
    "registration_id": ["registration id", "registration_id", "reg id", "team id",
                        "registration number", "id"],
    "team_name": ["team name", "team_name", "team"],
    "college": ["college", "college name", "institution", "institute", "university"],
    "leader_name": ["leader name", "leader_name", "team leader", "leader",
                    "captain name", "captain"],
    "leader_email": ["leader email", "leader_email", "leader mail"],
    "leader_phone": ["leader phone", "leader_phone", "leader mobile",
                     "leader contact", "leader whatsapp"],
    "participant_name": ["participant name", "participant_name", "member name",
                         "name", "full name", "student name"],
    "email": ["email", "email id", "mail", "e-mail"],
    "phone": ["phone", "phone number", "mobile", "mobile number", "contact",
              "whatsapp", "whatsapp number"],
    "is_leader": ["is leader", "is_leader", "leader?", "leader flag", "role"],
}
for _n in (2, 3, 4):
    _ALIASES[f"member{_n}_name"] = [f"member {_n} name", f"member{_n} name",
                                   f"member {_n}", f"member{_n}", f"participant {_n} name"]
    _ALIASES[f"member{_n}_email"] = [f"member {_n} email", f"member{_n} email"]
    _ALIASES[f"member{_n}_phone"] = [f"member {_n} phone", f"member{_n} phone",
                                    f"member {_n} mobile", f"member{_n} mobile"]

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_TRUTHY = {"yes", "y", "true", "1", "leader", "captain", "team leader"}


def _norm(header: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(header).strip().lower()).strip()


def parse_file(filename: str, data: bytes) -> tuple[list[str], list[dict]]:
    """Return (headers, rows as header->string dicts). Raises ValueError."""
    lower = filename.lower()
    if lower.endswith(".csv"):
        text = data.decode("utf-8-sig", errors="replace")
        reader = csv.reader(io.StringIO(text))
        raw = [row for row in reader if any(c.strip() for c in row)]
    elif lower.endswith((".xlsx", ".xlsm")):
        wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        ws = wb.active
        raw = []
        for row in ws.iter_rows(values_only=True):
            cells = ["" if c is None else str(c).strip() for c in row]
            if any(cells):
                raw.append(cells)
        wb.close()
    else:
        raise ValueError("Only .xlsx and .csv files are supported")
    if not raw:
        raise ValueError("File is empty")
    headers = [h.strip() for h in raw[0]]
    if not any(headers):
        raise ValueError("First row must contain column headers")
    rows = []
    for cells in raw[1:]:
        padded = cells + [""] * (len(headers) - len(cells))
        rows.append({h: (padded[i].strip() if i < len(padded) else "")
                     for i, h in enumerate(headers) if h})
    return [h for h in headers if h], rows


def detect_format(headers: list[str]) -> str:
    normed = {_norm(h) for h in headers}
    team_markers = {"leader name", "team leader", "member 2 name", "member2 name"}
    if normed & team_markers:
        return "team"
    return "participant"


def suggest_mapping(headers: list[str], sheet_format: str) -> dict[str, str | None]:
    fields = TEAM_FIELDS if sheet_format == "team" else PARTICIPANT_FIELDS
    by_norm = {_norm(h): h for h in headers}
    mapping: dict[str, str | None] = {}
    used: set[str] = set()
    for field in fields:
        mapping[field] = None
        for alias in _ALIASES.get(field, [field.replace("_", " ")]):
            hit = by_norm.get(_norm(alias))
            if hit and hit not in used:
                mapping[field] = hit
                used.add(hit)
                break
    return mapping


def _get(row: dict, mapping: dict, field: str) -> str:
    header = mapping.get(field)
    return row.get(header, "").strip() if header else ""


def _check_member(errors, row_no, reg, label, email):
    if email and not _EMAIL_RE.match(email):
        errors.append({"row": row_no, "registration_id": reg,
                       "message": f"{label}: invalid email '{email}'"})
        return False
    return True


def build_teams(rows, mapping, sheet_format, existing_reg_ids):
    """Validate rows into team dicts. Returns (valid_teams, errors).

    errors: [{row, registration_id, message}] — row is 1-based sheet row
    (header is row 1). Teams with any error are excluded from valid_teams.
    """
    errors: list[dict] = []
    teams: dict[str, dict] = {}
    order: list[str] = []

    def err(row_no, reg, msg):
        errors.append({"row": row_no, "registration_id": reg or None, "message": msg})

    for idx, row in enumerate(rows):
        row_no = idx + 2
        reg = _get(row, mapping, "registration_id")
        team_name = _get(row, mapping, "team_name")
        college = _get(row, mapping, "college")
        if not reg:
            err(row_no, reg, "Missing registration ID")
            continue
        if sheet_format == "team":
            if reg in teams:
                err(row_no, reg, "Duplicate registration ID in file")
                teams[reg]["_bad"] = True
                continue
            members = []
            leader = _get(row, mapping, "leader_name")
            if not leader:
                err(row_no, reg, "Missing leader name")
            else:
                members.append({"name": leader,
                                "email": _get(row, mapping, "leader_email") or None,
                                "phone": _get(row, mapping, "leader_phone") or None,
                                "is_leader": True})
            for n in (2, 3, 4):
                name = _get(row, mapping, f"member{n}_name")
                if name:
                    members.append({"name": name,
                                    "email": _get(row, mapping, f"member{n}_email") or None,
                                    "phone": _get(row, mapping, f"member{n}_phone") or None,
                                    "is_leader": False})
            team = {"registration_id": reg, "name": team_name, "college": college,
                    "participants": members, "_row": row_no, "_bad": False}
            teams[reg] = team
            order.append(reg)
        else:
            name = _get(row, mapping, "participant_name")
            if reg not in teams:
                teams[reg] = {"registration_id": reg, "name": team_name,
                              "college": college, "participants": [],
                              "_row": row_no, "_bad": False}
                order.append(reg)
            team = teams[reg]
            if team_name and team["name"] and team_name != team["name"]:
                err(row_no, reg, "Team name differs between rows of same registration ID")
                team["_bad"] = True
            if college and team["college"] and college != team["college"]:
                err(row_no, reg, "College differs between rows of same registration ID")
                team["_bad"] = True
            if not name:
                err(row_no, reg, "Missing participant name")
                team["_bad"] = True
                continue
            team["participants"].append({
                "name": name,
                "email": _get(row, mapping, "email") or None,
                "phone": _get(row, mapping, "phone") or None,
                "is_leader": _get(row, mapping, "is_leader").lower() in _TRUTHY,
            })

    valid = []
    for reg in order:
        team = teams[reg]
        row_no = team["_row"]
        bad = team["_bad"]
        if not team["name"]:
            err(row_no, reg, "Missing team name"); bad = True
        if not team["college"]:
            err(row_no, reg, "Missing college"); bad = True
        members = team["participants"]
        if not members:
            err(row_no, reg, "Team has no members"); bad = True
        if len(members) > 4:
            err(row_no, reg, f"Team size {len(members)} exceeds maximum 4"); bad = True
        leaders = sum(m["is_leader"] for m in members)
        if members and leaders != 1:
            err(row_no, reg, f"Team must have exactly one leader; found {leaders}")
            bad = True
        seen = set()
        for m in members:
            key = m["name"].lower()
            if key in seen:
                err(row_no, reg, f"Duplicate member name '{m['name']}' in team")
                bad = True
            seen.add(key)
            if not _check_member(errors, row_no, reg,
                                 f"Member '{m['name']}'", m["email"] or ""):
                bad = True
        if reg in existing_reg_ids:
            err(row_no, reg, "Registration ID already exists in database (skipped)")
            bad = True
        if not bad:
            valid.append({k: team[k] for k in
                          ("registration_id", "name", "college", "participants")})
    return valid, errors


def file_hash(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

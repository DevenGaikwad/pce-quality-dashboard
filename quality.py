"""Independent synthetic quality-workflow model. No employer records or schemas."""
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime
from zoneinfo import ZoneInfo

YES, NO = "YES", "NO"
STAGES = ("Incoming", "In-process", "Final")
CLOCKS = ("ETT", "EMI/EMC")
REMINDER_DAYS = 21
TIMEZONE = ZoneInfo("Asia/Kolkata")
BINARY = {YES, NO}

# Each sheet uses the first field as its row identifier.
SCHEMAS = {
    "Projects": ("Project", "Description", "Client", "Status"),
    "Documents": ("Document", "Project", "Description", "Required", "Verified", "File"),
    "Approvals": ("Approval", "Project", "Agency", "Required", "Approved"),
    "Inspections": ("Inspection", "Project", "Stage", "Required", "Passed"),
    "Type Tests": ("Test", "Project", "Kind", "Required", "Completed", "Due"),
    "Dispatch": ("Project", "Status", "Updated"),
    "Corrective Actions": ("Action", "Project", "Kind", "Status"),
}
# Explicit legacy aliases for this demonstration schema only.
ALIASES = {"Third Party Approval Inspection": "Approvals", "TypeTests": "Type Tests"}
FLAG_FIELDS = {
    "Documents": ("Required", "Verified"),
    "Approvals": ("Required", "Approved"),
    "Inspections": ("Required", "Passed"),
    "Type Tests": ("Required", "Completed"),
}
STATUS = {
    "Projects": {"Open", "Closed"},
    "Dispatch": {"Ready", "Pending"},
    "Corrective Actions": {"Open", "Closed"},
}


def today():
    return datetime.now(TIMEZONE).date()


def normal_flag(flag):
    return flag.strip().upper() if isinstance(flag, str) else flag


def required(row, field):
    return row.get("Required") == YES and row.get(field) != YES


def date_only(value):
    return value.date() if isinstance(value, datetime) else value


def test_state(row, on):
    if row["Required"] == NO:
        return "Not applicable"
    if row["Completed"] == YES:
        return "Complete"
    gap = (date_only(row["Due"]) - on).days
    if gap < 0:
        return "Overdue"
    if gap <= REMINDER_DAYS:
        return "Reminder due"
    return "Scheduled"


def hold_reasons(records, project, has_document):
    checks = (
        ("Documents", "Verified", "Document"),
        ("Approvals", "Approved", "Approval"),
        ("Inspections", "Passed", "Inspection"),
        ("Type Tests", "Completed", "Test"),
    )
    reasons = []
    for sheet, field, key in checks:
        for row in records[sheet]:
            if row["Project"] != project or row["Required"] != YES:
                continue
            if row[field] != YES:
                reasons.append(f"{row[key]} · {field.lower()} evidence pending")
            elif sheet == "Documents" and not has_document(row["File"]):
                reasons.append(f'{row[key]} · verified file missing')
    return reasons


@dataclass(frozen=True)
class Indicator:
    label: str
    sheet: str
    rows: tuple

    @property
    def value(self):
        return len(self.rows)


def indicators(data, on, has_document):
    waiting = lambda sheet, key: (r for r in data[sheet] if required(r, key))
    tests = data["Type Tests"]
    definitions = [
        ("Projects tracked", "Projects", data["Projects"]),
        ("Open projects", "Projects", (r for r in data["Projects"] if r["Status"] == "Open")),
        ("Closed projects", "Projects", (r for r in data["Projects"] if r["Status"] == "Closed")),
        ("Required documents", "Documents", (r for r in data["Documents"] if r["Required"] == YES)),
        ("Documents pending", "Documents", (r for r in data["Documents"] if r["Required"] == YES and (r["Verified"] != YES or not has_document(r["File"])))),
        ("Approvals pending", "Approvals", waiting("Approvals", "Approved")),
        ("Inspections pending", "Inspections", waiting("Inspections", "Passed")),
        ("ETT reminders", "Type Tests", (r for r in tests if r["Kind"] == "ETT" and test_state(r, on) in {"Reminder due", "Overdue"})),
        ("EMI/EMC reminders", "Type Tests", (r for r in tests if r["Kind"] == "EMI/EMC" and test_state(r, on) in {"Reminder due", "Overdue"})),
        ("Dispatch ready", "Projects", (r for r in data["Projects"] if not hold_reasons(data, r["Project"], has_document))),
        ("Dispatch on hold", "Projects", (r for r in data["Projects"] if hold_reasons(data, r["Project"], has_document))),
    ]
    definitions += [
        (f"Open {kind}", "Corrective Actions", tuple(
            r for r in data["Corrective Actions"] if r["Kind"] == kind and r["Status"] == "Open"
        ))
        for kind in ("CAPA", "NCR", "MNC")
    ]
    return [Indicator(label, sheet, tuple(rows)) for label, sheet, rows in definitions]


def validate(records, normalize_legacy=False):
    if set(records) != set(SCHEMAS):
        raise ValueError("Worksheet roster differs from the demo schema.")
    for sheet, fields in SCHEMAS.items():
        seen = set()
        for row in records[sheet]:
            if tuple(row) != fields:
                raise ValueError(f"{sheet}: headers in the wrong order.")
            identifier = row[fields[0]]
            if not isinstance(identifier, str) or not identifier or identifier != identifier.strip() or identifier.casefold() in seen:
                raise ValueError(f"{sheet}: blank or duplicate identifier.")
            seen.add(identifier.casefold())
            for flag in FLAG_FIELDS.get(sheet, ()):
                if normalize_legacy:
                    row[flag] = normal_flag(row[flag])
                if row[flag] not in BINARY:
                    raise ValueError(f"{sheet}: {flag} must be YES or NO.")
            for field, v in row.items():
                if field in ("Due", "Updated") or field in FLAG_FIELDS.get(sheet, ()):
                    continue
                if not isinstance(v, str) or (not v.strip() and field != "File"):
                    raise ValueError(f"{sheet}: {field} must be text.")
            if sheet in STATUS and row["Status"] not in STATUS[sheet]:
                raise ValueError(f"{sheet}: unknown status.")
            if sheet == "Inspections" and row["Stage"] not in STAGES:
                raise ValueError("Unsupported inspection stage.")
            if sheet == "Type Tests":
                if row["Kind"] not in CLOCKS or (row["Due"] is not None and not isinstance(row["Due"], date)):
                    raise ValueError("Invalid type-test kind or date.")
                if row["Required"] == YES and row["Due"] is None:
                    raise ValueError("A required test needs a due date.")
            if sheet == "Dispatch" and row["Updated"] is not None and not isinstance(row["Updated"], datetime):
                raise ValueError("Invalid dispatch timestamp.")
            if sheet == "Corrective Actions" and row["Kind"] not in {"CAPA", "NCR", "MNC"}:
                raise ValueError("Unknown corrective action type.")
    projects = {r["Project"]: r["Status"] for r in records["Projects"]}
    for sheet, rows in records.items():
        if sheet != "Projects" and any(r["Project"] not in projects for r in rows):
            raise ValueError(f"{sheet}: unknown project.")
    for sheet, field in (("Approvals", "Agency"), ("Inspections", "Stage"), ("Type Tests", "Kind")):
        keys = Counter((r["Project"], r[field].strip().casefold()) for r in records[sheet])
        if any(n > 1 for n in keys.values()):
            raise ValueError(f"{sheet}: duplicate {field.lower()} for a project.")
    dispatch = {r["Project"]: r["Status"] for r in records["Dispatch"]}
    if set(projects) != set(dispatch) or any((status == "Closed") != (dispatch[pid] == "Ready") for pid, status in projects.items()):
        raise ValueError("Project closure and dispatch state are inconsistent.")

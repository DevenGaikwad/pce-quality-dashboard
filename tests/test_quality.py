from datetime import date, timedelta
from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile

from openpyxl import load_workbook
from pypdf import PdfWriter
import pytest

from quality import SCHEMAS, hold_reasons, indicators, test_state as reminder_state, validate
from storage import Store, StaleWorkbook, csv_bytes, decode, excel_bytes, validate_upload

ON = date(2026, 12, 12)


@pytest.fixture
def store(tmp_path):
    result = Store(tmp_path, clock=lambda: ON)
    result.seed()
    return result


def pdf(title):
    doc = PdfWriter()
    doc.add_blank_page(width=612, height=792)
    doc.add_metadata({"/Title": title})
    output = BytesIO()
    doc.write(output)
    return output.getvalue()


def test_workbook_shape_and_values(store):
    snapshot = store.read()
    assert set(snapshot.records) == set(SCHEMAS)
    book = load_workbook(store.path)
    assert all(w.sheet_state == "visible" and not w.defined_names for w in book)
    assert all(len(w.title) <= 31 and tuple(c.value for c in w[1]) == SCHEMAS[w.title] for w in book)
    assert not book.defined_names
    assert snapshot.fingerprint == sha256(store.path.read_bytes()).hexdigest()
    book.close()


def test_golden_indicators_and_drilldowns(store):
    records = store.read().records
    expected = [5, 4, 1, 4, 1, 2, 1, 1, 1, 3, 2, 1, 1, 1]
    actual = indicators(records, ON, store.document)
    assert [k.value for k in actual] == expected
    assert all(k.value == len(k.rows) and all(r in records[k.sheet] for r in k.rows) for k in actual)


@pytest.mark.parametrize(("delta", "status"), [(-1, "Overdue"), (0, "Reminder due"), (21, "Reminder due"), (22, "Scheduled")])
def test_reminder_boundaries(delta, status):
    for clock in ("ETT", "EMI/EMC"):
        assert reminder_state(dict(Kind=clock, Required="YES", Completed="NO", Due=ON + timedelta(days=delta)), ON) == status


@pytest.mark.parametrize(("required", "completed", "label"), [("NO", "NO", "Not applicable"), ("YES", "YES", "Complete")])
def test_reminder_applicability(required, completed, label):
    assert reminder_state(dict(Required=required, Completed=completed, Due=None), ON) == label


@pytest.mark.parametrize("status", [" yes ", "", "N/A", "MAYBE", None])
def test_strict_persisted_status(store, status):
    start = store.read()
    with pytest.raises(ValueError, match="YES or NO"):
        store.update(start, "Approvals", "AP-102", {"Approved": status})
    assert store.read().fingerprint == start.fingerprint


def test_legacy_binary_and_unknown_sheet(store):
    records = store.read().records
    records["Approvals"][0]["Approved"] = " yes "
    assert decode(excel_bytes(records))["Approvals"][0]["Approved"] == "YES"
    with pytest.raises(ValueError):
        decode(excel_bytes(records), normalize_legacy=False)
    book = load_workbook(store.path)
    book.create_sheet("Unknown")
    buf = BytesIO()
    book.save(buf)
    with pytest.raises(ValueError, match="Unknown"):
        decode(buf.getvalue())


def test_legacy_alias_and_collision(store):
    book = load_workbook(store.path)
    book["Type Tests"].title = "TypeTests"
    buf = BytesIO()
    book.save(buf)
    assert "Type Tests" in decode(buf.getvalue())
    book.copy_worksheet(book["TypeTests"]).title = "Type Tests"
    buf = BytesIO()
    book.save(buf)
    with pytest.raises(ValueError, match="duplicate"):
        decode(buf.getvalue())


def test_distinct_agencies_and_duplicates(store):
    records = store.read().records
    validate(records)
    records["Approvals"][3]["Agency"] = records["Approvals"][2]["Agency"].lower()
    with pytest.raises(ValueError, match="duplicate agency"):
        validate(records)


def test_stale_write_backup_and_restart(store):
    start = store.read()
    result = store.update(start, "Approvals", "AP-102", {"Approved": "YES"})
    assert result.fingerprint != start.fingerprint
    assert (store.root / "backups" / (start.fingerprint + ".xlsx")).is_file()
    with pytest.raises(StaleWorkbook):
        store.update(start, "Inspections", "IN-103", {"Passed": "YES"})
    reopened = Store(store.root, clock=lambda: ON)
    reopened.seed()
    assert reopened.read() == result


def test_excel_lock_detection(store):
    with (store.root / ("~$" + store.path.name)).open("w") as handle:
        handle.write("simulated lock")
    with pytest.raises(ValueError, match="Close the workbook"):
        store.update(store.read(), "Approvals", "AP-102", {"Approved": "YES"})


def test_dispatch_sync_and_hold(store):
    start = store.read()
    assert hold_reasons(start.records, "DEMO-102", store.document)
    with pytest.raises(ValueError, match="Dispatch hold"):
        store.dispatch(start, "DEMO-102", close=True)
    assert store.read() == start
    closed = store.dispatch(start, "DEMO-101", close=True)
    assert closed.records["Projects"][0]["Status"] == "Closed"
    assert closed.records["Dispatch"][0]["Status"] == "Ready"
    assert closed.records["Dispatch"][0]["Updated"] is not None
    reopened = store.dispatch(closed, "DEMO-101", close=False)
    assert reopened.records["Projects"][0]["Status"] == "Open"
    assert reopened.records["Dispatch"][0]["Status"] == "Pending"


def test_attachment_persistence_and_invalid_paths(store):
    original = pdf("Original")
    snapshot = store.save_document(store.read(), "DOC-102", "YES", ("demo.pdf", original))
    record = next(r for r in snapshot.records["Documents"] if r["Document"] == "DOC-102")
    assert Store(store.root).document(record["File"]) == original
    assert store.document("../" + record["File"]) is None
    assert store.document("plain.pdf") is None
    assert store.attach("example.pdf", pdf("A")) != store.attach("example.pdf", pdf("B"))
    with pytest.raises(ValueError, match="require"):
        store.save_document(store.read(), "DOC-104", "YES", None)


def test_invalid_upload_and_sync_failure_rollback(store, monkeypatch):
    start = store.read()
    with pytest.raises(ValueError):
        store.save_document(start, "DOC-102", "YES", ("bad.pdf", b"junk"))
    evidence = pdf("Unsaved")
    files = set(store.documents.iterdir())
    import storage
    original_replace = storage._replace

    def fail_workbook(path, value):
        if path == store.path:
            raise PermissionError("simulated workbook write failure")
        return original_replace(path, value)

    monkeypatch.setattr(storage, "_replace", fail_workbook)
    with pytest.raises(PermissionError):
        store.save_document(start, "DOC-102", "YES", ("synthetic.pdf", evidence))
    assert set(store.documents.iterdir()) == files
    assert store.read() == start


def test_typed_exports_and_text_safety(store):
    records = store.read().records
    records["Projects"][0]["Description"] = "=example text"
    xlsx = excel_bytes(records)
    book = load_workbook(BytesIO(xlsx))
    assert book["Projects"]["B2"].data_type == "s"
    assert book["Projects"]["B2"].value == "=example text"
    assert book["Type Tests"]["F2"].data_type == "d"
    book.close()
    assert "'=example text" in csv_bytes(records["Projects"], SCHEMAS["Projects"]).decode("utf-8-sig")
    with ZipFile(BytesIO(xlsx)) as archive:
        assert not any("externalLinks" in p or "vbaProject" in p for p in archive.namelist())


def test_invalid_office_evidence():
    out = BytesIO()
    with ZipFile(out, "w") as archive:
        archive.writestr("[Content_Types].xml", "demo")
    with pytest.raises(ValueError, match="structure"):
        validate_upload("blank.docx", out.getvalue())

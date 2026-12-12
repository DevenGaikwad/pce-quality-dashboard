"""Workbook transactions and uploaded evidence for a local demo."""
import csv
import hashlib
import io
import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from zipfile import ZipFile, BadZipFile

from filelock import FileLock
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill
from PIL import Image
from pypdf import PdfReader, PdfWriter
from pypdf.errors import PyPdfError

from fixture import sample
from quality import ALIASES, SCHEMAS, TIMEZONE, YES, hold_reasons, today, validate
from datetime import datetime

LIMIT = 5 * 1024 * 1024
DOC_PATTERN = re.compile(r"[a-f0-9]{64}\.(?:pdf|png|jpeg|docx|xlsx)\Z")


class StaleWorkbook(ValueError):
    pass


def decode(data, normalize_legacy=True):
    book = load_workbook(io.BytesIO(data), read_only=True, data_only=False, keep_links=False)
    try:
        records = {}
        for sheet in book:
            canonical = ALIASES.get(sheet.title, sheet.title)
            if canonical not in SCHEMAS or canonical in records or sheet.sheet_state != "visible":
                raise ValueError(f"Unknown, duplicate or non-visible worksheet: {sheet.title}.")
            expected = SCHEMAS[canonical]
            if sheet.max_row > 5000 or sheet.max_column != len(expected):
                raise ValueError(f"Unexpected dimensions for {sheet.title}.")
            rows = sheet.iter_rows()
            header = tuple(cell.value for cell in next(rows, ()))
            if header != expected:
                raise ValueError(f"Invalid header for {sheet.title}.")
            records[canonical] = []
            for row in rows:
                if any(c.data_type == "f" for c in row):
                    raise ValueError("Workbook formulas are outside the demo data schema.")
                values = [c.value for c in row]
                if any(v is not None for v in values):
                    entry = dict(zip(header, values, strict=True))
                    if canonical == "Documents" and entry["File"] is None:
                        entry["File"] = ""
                    records[canonical].append(entry)
        validate(records, normalize_legacy)
        return records
    finally:
        book.close()


def excel_bytes(records):
    book = Workbook()
    book.remove(book.active)
    for sheet, headers in SCHEMAS.items():
        ws = book.create_sheet(sheet)
        ws.freeze_panes = "A2"
        ws.append(headers)
        for header in ws[1]:
            header.fill = PatternFill(fill_type="solid", fgColor="193D56")
            header.font = Font(bold=True, color="FFFFFF")
            ws.column_dimensions[header.column_letter].width = 22
        for entry in records[sheet]:
            ws.append([entry[name] for name in headers])
            for cell, key in zip(ws[ws.max_row], headers, strict=True):
                if isinstance(entry[key], str):
                    cell.data_type = "s"
        ws.auto_filter.ref = ws.dimensions
    stream = io.BytesIO()
    book.save(stream)
    book.close()
    return stream.getvalue()


def csv_bytes(rows, columns):
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=columns)
    writer.writeheader()
    for row in rows:
        entry = {}
        for key in columns:
            value = row[key]
            if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
                value = "'" + value
            entry[key] = value
        writer.writerow(entry)
    return output.getvalue().encode("utf-8-sig")


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def _replace(path, content):
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=".write-")
    temp = Path(name)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def validate_upload(filename, data):
    if not data or len(data) > LIMIT:
        raise ValueError("Choose a nonempty evidence file of at most 5 MB.")
    extension = PurePosixPath(filename).suffix.lower().lstrip(".")
    if extension == "jpg":
        extension = "jpeg"
    try:
        if extension == "pdf":
            if not data.startswith(b"%PDF-"):
                raise ValueError("Invalid PDF header.")
            pdf = PdfReader(io.BytesIO(data), strict=True)
            if pdf.is_encrypted or not 1 <= len(pdf.pages) <= 100:
                raise ValueError("Choose an unencrypted PDF with 1–100 pages.")
        elif extension in {"png", "jpeg"}:
            with Image.open(io.BytesIO(data)) as image:
                if image.format != extension.upper() or image.width * image.height > 20_000_000:
                    raise ValueError("Unsupported image format or dimensions.")
                image.verify()
        elif extension in {"docx", "xlsx"}:
            with ZipFile(io.BytesIO(data)) as archive:
                info = archive.infolist()
                names = [item.filename for item in info]
                required_part = "word/document.xml" if extension == "docx" else "xl/workbook.xml"
                if len(info) > 400 or sum(i.file_size for i in info) > 25_000_000 or "[Content_Types].xml" not in names or required_part not in names:
                    raise ValueError("Office document structure is invalid or oversized.")
                if any("vbaproject" in name.lower() or "externallinks/" in name.lower() for name in names):
                    raise ValueError("Macro projects and external workbook links are unsupported.")
                if archive.testzip() is not None:
                    raise ValueError("The Office document has a bad ZIP member.")
        else:
            raise ValueError("Choose a PDF, PNG, JPEG, DOCX or XLSX.")
    except (OSError, BadZipFile, KeyError, IndexError, EOFError, PyPdfError) as exc:
        raise ValueError("Evidence could not be read as the named format.") from exc
    return extension


@dataclass(frozen=True)
class Snapshot:
    records: dict
    fingerprint: str


class Store:
    def __init__(self, root, clock=today):
        self.root = Path(root).expanduser().resolve()
        self.clock = clock
        self.root.mkdir(parents=True, exist_ok=True)
        self.documents = self.root / "documents"
        self.documents.mkdir(exist_ok=True)
        if self.documents.is_symlink():
            raise ValueError("The evidence root must be a local directory.")
        self.path = self.root / "DEMO-quality.xlsx"
        self.lock = FileLock(str(self.root / "workbook.lock"), timeout=5)

    def seed(self):
        with self.lock:
            if self.path.exists():
                return
            records = sample(self.clock())
            for row in records["Documents"]:
                if row["Verified"] == YES:
                    writer = PdfWriter()
                    writer.add_blank_page(width=612, height=792)
                    writer.add_metadata({"/Title": row["Document"] + " · Synthetic demo evidence"})
                    output = io.BytesIO()
                    writer.write(output)
                    row["File"] = self.attach(row["Document"] + ".pdf", output.getvalue())
            validate(records)
            _replace(self.path, excel_bytes(records))

    def read(self):
        data = self.path.read_bytes()
        if len(data) > LIMIT:
            raise ValueError("The demo workbook exceeded its 5 MB limit.")
        return Snapshot(decode(data), _digest(data))

    def document(self, name):
        if not isinstance(name, str) or not DOC_PATTERN.fullmatch(name):
            return None
        path = self.documents / name
        if path.is_symlink() or not path.is_file() or path.stat().st_size > LIMIT:
            return None
        data = path.read_bytes()
        return data if _digest(data) == name.split(".")[0] else None

    def attach(self, filename, data):
        extension = validate_upload(filename, data)
        name = _digest(data) + "." + extension
        path = self.documents / name
        if path.is_symlink():
            raise ValueError("The attachment destination must be a regular file.")
        if self.document(name) is None:
            _replace(path, data)
        return name

    def write(self, fingerprint, change, new_documents=()):
        with self.lock:
            if (self.root / ("~$" + self.path.name)).exists():
                raise ValueError("Close the workbook in Excel before saving.")
            old = self.path.read_bytes()
            if _digest(old) != fingerprint:
                raise StaleWorkbook("The workbook changed. Reload and retry your update.")
            records = decode(old)
            replaced = False
            try:
                change(records)
                validate(records)
                version = excel_bytes(records)
                decode(version, normalize_legacy=False)
                backups = self.root / "backups"
                if backups.is_symlink():
                    raise ValueError("The backup directory must be local.")
                backups.mkdir(exist_ok=True)
                backup = backups / (_digest(old) + ".xlsx")
                if not backup.exists():
                    _replace(backup, old)
                if self.path.read_bytes() != old:
                    raise StaleWorkbook("An external editor changed the workbook. Reload and retry.")
                _replace(self.path, version)
                replaced = True
                return self.read()
            finally:
                if not replaced:
                    for key in new_documents:
                        (self.documents / key).unlink(missing_ok=True)

    def update(self, snapshot, sheet, identifier, values):
        fields = {
            "Documents": {"Verified", "File"},
            "Approvals": {"Approved"},
            "Inspections": {"Passed"},
            "Type Tests": {"Completed", "Due"},
            "Corrective Actions": {"Status"},
        }
        if sheet not in fields or not set(values) <= fields[sheet]:
            raise ValueError("Update fields outside this workflow are unsupported.")

        def change(records):
            row = next((r for r in records[sheet] if r[SCHEMAS[sheet][0]] == identifier), None)
            if row is None:
                raise ValueError("The selected record is missing.")
            if next(r for r in records["Projects"] if r["Project"] == row["Project"])["Status"] == "Closed":
                raise ValueError("Reopen the project before changing its evidence.")
            row.update(values)
            if sheet == "Documents" and row["Verified"] == YES and self.document(row["File"]) is None:
                raise ValueError("Verified documents require a readable stored attachment.")
        return self.write(snapshot.fingerprint, change)

    def dispatch(self, snapshot, project, close):
        def change(records):
            row = next((r for r in records["Projects"] if r["Project"] == project), None)
            if row is None:
                raise ValueError("Project not found.")
            if (row["Status"] == "Closed") == close:
                raise ValueError("This project is already in that state.")
            if close:
                holds = hold_reasons(records, project, self.document)
                if holds:
                    raise ValueError("Dispatch hold: " + "; ".join(holds))
            row["Status"] = "Closed" if close else "Open"
            state = next(r for r in records["Dispatch"] if r["Project"] == project)
            state["Status"] = "Ready" if close else "Pending"
            state["Updated"] = datetime.now(TIMEZONE).replace(tzinfo=None, microsecond=0)
        return self.write(snapshot.fingerprint, change)

    def save_document(self, snapshot, key, status, payload):
        """Commit a content-addressed attachment and its workbook reference together."""
        def change(records):
            row = next((r for r in records["Documents"] if r["Document"] == key), None)
            if row is None:
                raise ValueError("The selected document is missing.")
            project = next(r for r in records["Projects"] if r["Project"] == row["Project"])
            if project["Status"] == "Closed":
                raise ValueError("Reopen the project before changing its evidence.")
            if status not in {YES, "NO"}:
                raise ValueError("Verified must be YES or NO.")
            if payload:
                filename, data = payload
                ext = validate_upload(filename, data)
                name = _digest(data) + "." + ext
                if self.document(name) is None:
                    self.attach(filename, data)
                    created.append(name)
                row["File"] = name
            if status == YES and self.document(row["File"]) is None:
                raise ValueError("Verified documents require a readable stored attachment.")
            row["Verified"] = status

        created = []
        return self.write(snapshot.fingerprint, change, created)

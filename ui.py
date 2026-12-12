import os
from pathlib import Path
from tempfile import mkdtemp
from zipfile import BadZipFile

import pandas as pd
import streamlit as st
from filelock import Timeout
from openpyxl.utils.exceptions import InvalidFileException
from pypdf.errors import PyPdfError

from quality import SCHEMAS, YES, NO, hold_reasons, indicators, test_state
from storage import Store, csv_bytes, excel_bytes


def begin(title, guidance):
    st.header(title)
    st.caption("Synthetic demonstration · independent recreation of a student internship workflow")
    st.write(guidance)
    try:
        if "demo_root" not in st.session_state:
            st.session_state.demo_root = os.environ.get("PCE_DEMO_DATA") or mkdtemp(prefix="pce-quality-demo-")
        store = Store(Path(st.session_state.demo_root))
        store.seed()
        snapshot = store.read()
    except (OSError, ValueError, Timeout, BadZipFile, InvalidFileException):
        st.error("The demo workbook is unavailable. Close external editors and reload, or configure a new demo directory.")
        st.stop()
    if st.session_state.get("notice"):
        st.success(st.session_state.pop("notice"))
    return store, snapshot


def table(sheet, rows):
    records = [{k: v for k, v in row.items() if k != "File"} for row in rows]
    if records:
        st.dataframe(pd.DataFrame(records), width="stretch", hide_index=True)
    else:
        st.info(f"No matching {sheet.lower()} records.")


def apply(change, notice):
    try:
        change()
    except (ValueError, OSError, Timeout, PyPdfError) as exc:
        message = str(exc) if isinstance(exc, ValueError) else "The evidence or workbook could not be saved. Reload or close any external editor."
        st.error(message)
    else:
        st.session_state.notice = notice
        st.rerun()


def select_id(sheet, entries):
    return st.selectbox(f"{sheet} record", [r[SCHEMAS[sheet][0]] for r in entries], index=0 if entries else None)


def edit_binary(store, snapshot, sheet, field):
    rows = snapshot.records[sheet]
    key = select_id(sheet, rows)
    if key is None:
        return
    row = next(r for r in rows if r[SCHEMAS[sheet][0]] == key)
    with st.form("update-" + sheet):
        flag = st.radio(field, (YES, NO), index=(0 if row[field] == YES else 1), horizontal=True)
        save = st.form_submit_button("Save " + field.lower(), type="primary")
    if save:
        apply(lambda: store.update(snapshot, sheet, key, {field: flag}), f"{key} updated.")


def home():
    store, snapshot = begin("Quality Department Main Dashboard",
                            "Review inspection, approvals and dispatch from one Excel snapshot.")
    kpis = indicators(snapshot.records, store.clock(), store.document)
    for start in range(0, len(kpis), 4):
        group = kpis[start:start + 4]
        for column, item in zip(st.columns(4), group):
            column.metric(item.label, item.value, border=True)
    st.subheader("KPI drill-down")
    label = st.selectbox("Choose an indicator", [item.label for item in kpis])
    active = next(item for item in kpis if item.label == label)
    st.caption(f"{active.value} matching rows from the same workbook snapshot. Business date: {store.clock().isoformat()}.")
    table(active.sheet, active.rows)


def projects():
    store, snapshot = begin("Quality Department – Project Workflow",
                            "Inspect each fictional project and its evidence, approvals, tests and corrective actions.")
    data = snapshot.records
    table("Projects", data["Projects"])
    project = st.selectbox("Project", [r["Project"] for r in data["Projects"]])
    reasons = hold_reasons(data, project, store.document)
    st.subheader("Dispatch evidence")
    if reasons:
        st.warning(" · ".join(reasons))
    else:
        st.success("Applicable evidence is complete.")
    rows = [r for r in data["Corrective Actions"] if r["Project"] == project]
    with st.expander("Corrective, NCR and MNC records", expanded=True):
        table("Corrective Actions", rows)
        action = select_id("Corrective Actions", rows)
        if action:
            row = next(r for r in rows if r["Action"] == action)
            with st.form("corrective"):
                status = st.selectbox("Corrective action status", ["Open", "Closed"], index=int(row["Status"] == "Closed"))
                submit = st.form_submit_button("Save corrective action")
            if submit:
                apply(lambda: store.update(snapshot, "Corrective Actions", action, {"Status": status}), f"{action} updated.")


def documents():
    store, snapshot = begin("Required Documents Dashboard",
                            "See required evidence and download stored files. Upload only fictional demonstration evidence.")
    data = snapshot.records["Documents"]
    table("Documents", data)
    key = select_id("Documents", data)
    if not key:
        return
    selected = next(row for row in data if row["Document"] == key)
    evidence = store.document(selected["File"])
    if evidence:
        ext = selected["File"].rsplit(".", 1)[1]
        st.download_button("Download stored evidence", evidence, file_name=key + "." + ext, mime="application/octet-stream")
    else:
        st.info("No stored evidence for this record.")
    with st.form("evidence-upload"):
        upload = st.file_uploader("Demo evidence (up to 5 MB)", type=["pdf", "png", "jpeg", "jpg", "docx", "xlsx"])
        state = st.radio("Verified", (YES, NO), index=int(selected["Verified"] == NO), horizontal=True)
        submit = st.form_submit_button("Save evidence and status", type="primary")
    if submit:
        payload = (upload.name, upload.getvalue()) if upload else None
        apply(lambda: store.save_document(snapshot, key, state, payload), f"{key} updated.")


def approvals():
    store, snapshot = begin("Third-Party Approval and Inspection",
                            "Track each fictional agency independently. A project can have several applicable approvals.")
    table("Approvals", snapshot.records["Approvals"])
    edit_binary(store, snapshot, "Approvals", "Approved")


def inspection():
    store, snapshot = begin("Inspection and Testing Workflow",
                            "Review the inspection stages and the independent ETT and EMI/EMC reminder clocks.")
    st.subheader("Inspection stages")
    table("Inspections", snapshot.records["Inspections"])
    edit_binary(store, snapshot, "Inspections", "Passed")
    st.subheader("Type-test reminders")
    rows = snapshot.records["Type Tests"]
    on = store.clock()
    table("Type Tests", [dict(row, Reminder=test_state(row,on)) for row in rows])
    key = select_id("Type Tests", rows)
    if key:
        row = next(r for r in rows if r["Test"] == key)
        with st.form("test-update"):
            completed = st.radio("Completed", (YES, NO), index=int(row["Completed"] == NO), horizontal=True)
            due = st.date_input("Due date", value=row["Due"])
            submit = st.form_submit_button("Save type-test status")
        if submit:
            apply(lambda: store.update(snapshot, "Type Tests", key, {"Completed": completed, "Due": due}), f"{key} updated.")


def dispatch():
    store, snapshot = begin("Dispatch Clearance Dashboard",
                            "Review the evidence gates before recording clearance. Project closure and dispatch status are saved together.")
    data = snapshot.records
    projects = data["Projects"]
    summary = []
    for row in projects:
        reasons = hold_reasons(data, row["Project"], store.document)
        summary.append({"Project": row["Project"], "Description": row["Description"],
                        "Current evidence": "Hold" if reasons else "Ready", "Hold reasons": " · ".join(reasons),
                        "Project status": row["Status"]})
    table("Dispatch", summary)
    key = st.selectbox("Project", [r["Project"] for r in projects])
    row = next(r for r in projects if r["Project"] == key)
    reasons = hold_reasons(data, key, store.document)
    if reasons:
        st.warning("On hold")
        for reason in reasons:
            st.write(reason)
    else:
        st.success("Ready. All applicable demo evidence is present.")
    closed = row["Status"] == "Closed"
    if st.button("Reopen project" if closed else "Record clearance and close project",
                 disabled=bool(reasons) and not closed, type="primary"):
        apply(lambda: store.dispatch(snapshot, key, close=not closed), f"{key} {'reopened' if closed else 'closed'}.")


def reports():
    store, snapshot = begin("Reports and Exports",
                            "Export the fictional workbook snapshot or the project register.")
    data = snapshot.records
    counts = pd.DataFrame(
        [{"State": k.label, "Projects": k.value} for k in indicators(data, store.clock(), store.document)
         if k.label in ("Dispatch ready", "Dispatch on hold")]
    )
    st.bar_chart(counts, x="State", y="Projects", color="#2b7596", height=260)
    st.caption("Each project contributes once to the current evidence readiness measure.")
    st.download_button("Download Excel workbook", excel_bytes(data), file_name="DEMO-quality-report.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    st.download_button("Download project CSV", csv_bytes(data["Projects"], SCHEMAS["Projects"]),
                       file_name="DEMO-project-register.csv", mime="text/csv")

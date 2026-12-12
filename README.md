# Power Control Engineers · Quality Workflow Dashboard Demo

I developed the original quality dashboard during my Quality Control, Quality Assurance and Electronics internship at **Power Control Engineers Pvt. Ltd., Pune**, from **28 May to 30 June 2026**. It used Python and Streamlit over a shared Excel workbook to organize inspection, documentation, approvals and dispatch readiness. This repository demonstrates those workflow concepts with independently written code and fictional data.

[Portfolio case study](https://deven-gaikwad.vercel.app/work/pce-quality-dashboard) · [Internship](https://deven-gaikwad.vercel.app/experience#pce) · [Contact](mailto:gdeven13@gmail.com)

![Main dashboard showing fourteen synthetic quality indicators](docs/screenshots/dashboard.png)

## Run locally

Use Python 3.12. Create a virtual environment and install the recorded dependency versions.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip check
.venv/bin/python -m streamlit run app.py
```

On Windows, use the following commands from the project folder in VS Code’s terminal.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open [localhost:8501](http://127.0.0.1:8501). The default bind address is loopback. Each browser session seeds its own disposable folder. Set `PCE_DEMO_DATA` to a new local demo directory to keep the fictional workbook and attachments across sessions. The app reuses a seeded workbook and records its prior content before a write. Use the demo with fictional records and attachments.

## Workflow views

| View | What it shows |
| --- | --- |
| Quality Department Main Dashboard | Fourteen indicators and filtered rows from the same Excel snapshot |
| Quality Department – Project Workflow | Project record and corrective-action, NCR and MNC status |
| Required Documents Dashboard | Applicability, verification, local attachments and downloads |
| Third-Party Approval and Inspection | Each project-agency approval tracked separately |
| Inspection and Testing Workflow | Inspection stages, ETT and EMI/EMC due dates |
| Dispatch Clearance Dashboard | Evidence holds and synchronized clearance and closure |
| Reports and Exports | Evidence readiness totals and Excel and CSV downloads |

[Documents capture](docs/screenshots/documents.png) · [Dispatch hold capture](docs/screenshots/dispatch-hold.png) · [Reports capture](docs/screenshots/reports.png)

## Architecture

```mermaid
flowchart TD
  Workbook["Synthetic Excel workbook"]
  Snapshot["Schema validation and content fingerprint"]
  Rules["Indicator predicates and workflow decisions"]
  Views["Streamlit pages, drill-down and reports"]
  Write["Locked update, backup and atomic replace"]
  Workbook --> Snapshot --> Rules --> Views
  Views -->|Approved change| Write
  Write --> Workbook
```

`fixture.py` seeds independent sample records. `quality.py` implements the eight-sheet demo schema, indicator rules, dispatch gates and the separate 21-day ETT and EMI/EMC reminder windows. `storage.py` checks input types and references, rejects stale writes, retains content-addressed backups and stores approved local attachments by digest. A failed attachment-and-workbook update cleans up newly stored bytes. `ui.py` reads a common snapshot for counts and drill-downs. Reports count each project once per current dispatch-readiness classification.

## Verification and scope

```bash
.venv/bin/python -m pytest -q
```

The demo is a local portfolio prototype. Linux and Chromium results are recorded in [verification](docs/verification.md). Live Windows and desktop Excel compatibility, persistent reminder history and an authenticated multi-operator deployment are outside the tested scope. The original company archive is maintained privately and remains a separate historical release candidate. Its records, asset bundle and workplace screenshots are absent from this repository. No software license is declared for this repository.

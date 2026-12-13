# Power Control Engineers · Quality Workflow Dashboard

A local Python and Streamlit dashboard that uses a shared Excel workbook to track inspection, documentation, third-party approvals and dispatch clearance. This synthetic demo documents a quality workflow prototype for Power Control Engineers. The demo uses independently written code and fictional projects, agencies and evidence files.

[Portfolio case study](https://deven-gaikwad.vercel.app/work/pce-quality-dashboard) · [Internship](https://deven-gaikwad.vercel.app/experience#pce) · [Portfolio contact](https://deven-gaikwad.vercel.app/contact)

[![Streamlit main dashboard with 14 quality indicators and sidebar navigation](docs/screenshots/dashboard.png)](docs/screenshots/dashboard.png)

**Main dashboard.** Fourteen indicators summarize the current workbook. Choose an indicator to see the same rows that contribute to its count. The image shows the ETT reminders drill-down.

[Workflow views](#workflow-views) · [Screenshot gallery](#screenshot-gallery) · [Run locally](#run-locally) · [Try the demo](#try-the-demo) · [Architecture](#architecture) · [Internship report](#internship-report) · [Verification](#verification)

## Workflow views

| View | What you can inspect |
| --- | --- |
| Main Dashboard | Fourteen quality indicators, including outstanding evidence, approvals and dispatch readiness. The selected indicator expands to its matching rows. |
| Project Workflow | The project register, dispatch hold reasons and the associated CAPA, NCR and MNC records. |
| Required Documents | Document applicability, verification, local uploads and evidence downloads. |
| Third-Party Approvals | Independent approval records by project and agency. A single project can have multiple applicable approvals. |
| Inspection & Testing | Incoming, in-process and final inspections, plus separate ETT and EMI/EMC type-test reminders. |
| Dispatch Clearance | Evidence-based readiness, explicit hold reasons and synchronized dispatch and project closure. |
| Reports and Exports | A project-level readiness chart and downloadable Excel and CSV outputs. |

## Screenshot gallery

These captures show the running Streamlit demo. Open any image for the full-resolution view.

### Project records and evidence

| Project Workflow | Required Documents |
| --- | --- |
| [![Project register with DEMO-102 selected and corrective-action records visible](docs/screenshots/project-workflow.png)](docs/screenshots/project-workflow.png) | [![Document register with a fictional inspection certificate available for download](docs/screenshots/documents.png)](docs/screenshots/documents.png) |
| Inspect the project-specific evidence requirements and the corrective-action status. | Review which evidence is applicable, check verification and download attachments. |

### Approvals and testing

| Third-Party Approvals | Inspection & Testing |
| --- | --- |
| [![Separate approval rows for two agencies reviewing DEMO-103](docs/screenshots/third-party-approvals.png)](docs/screenshots/third-party-approvals.png) | [![Inspection-stage records and the ETT and EMI/EMC reminder table](docs/screenshots/inspection-testing.png)](docs/screenshots/inspection-testing.png) |
| DEMO-103 has two agency records with independent approval states. | The inspection stage and each type-test clock are tracked separately. |

### Dispatch decisions

| On hold | Ready for clearance |
| --- | --- |
| [![Dispatch hold reasons for DEMO-102 with the clearance button disabled](docs/screenshots/dispatch-hold.png)](docs/screenshots/dispatch-hold.png) | [![Dispatch readiness for DEMO-101 with the clearance button enabled](docs/screenshots/dispatch-ready.png)](docs/screenshots/dispatch-ready.png) |
| DEMO-102 shows the evidence it still needs before clearance. | DEMO-101 can be closed once applicable evidence is present. |

### Reports and exports

[![Dispatch readiness chart with Excel and CSV download controls](docs/screenshots/reports.png)](docs/screenshots/reports.png)

Each project is counted once in the current readiness chart. Export the workbook snapshot or download the project register as CSV.

## Run locally

Use Python 3.12. From the repository folder, create a virtual environment and install the pinned dependencies.

On Linux:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip check
.venv/bin/python -m streamlit run app.py
```

On Windows, run these commands in the VS Code PowerShell terminal:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open [http://127.0.0.1:8501](http://127.0.0.1:8501) or the URL printed by Streamlit. A fresh browser session seeds its own disposable workbook and attachments. To persist the demo between sessions, set `PCE_DEMO_DATA` to a dedicated local folder before launching. Use fictional records and attachments.

## Try the demo

1. Open **Main Dashboard** and set **Choose an indicator** to **ETT reminders**. The seeded workbook shows one matching row.
2. Open **Third-Party Approvals** and compare **AP-103** with **AP-104**. Both refer to DEMO-103, with separate agencies and approval states.
3. In **Inspection & Testing**, compare **TT-102** (ETT, due in 21 days when freshly seeded) and **TT-103** (EMI/EMC, overdue). The two clocks are evaluated independently.
4. In **Dispatch Clearance**, select **DEMO-102** to inspect its hold reasons. Then select **DEMO-101**, record clearance and reopen it to see the project and dispatch states update together.
5. In **Required Documents**, download the seeded PDF for **DOC-101**. In **Reports and Exports**, download the Excel workbook and project CSV.

## Architecture

Excel is the source of record. A validated workbook snapshot feeds pages, counts and drill-downs. Changes pass through a single write path.

[![Monochrome quality dashboard flowchart showing the Excel snapshot, rules, Streamlit views, local evidence and locked workbook write](docs/figures/pce-architecture.svg)](docs/figures/pce-architecture.svg)

The workbook is validated into a snapshot for the quality rules and Streamlit views. Document availability contributes to readiness decisions. Proposed changes pass through a locked write and backup before the workbook is atomically replaced.

| Source | Responsibility |
| --- | --- |
| [fixture.py](fixture.py) | Seeds fictional projects and workflow records with relative reminder dates. |
| [quality.py](quality.py) | Defines the eight-sheet schema, shared KPI filters, independent 21-day reminder windows and evidence gates. |
| [storage.py](storage.py) | Checks workbook and attachment inputs, rejects stale writes, saves content-addressed backups, replaces the workbook atomically and cleans up newly written attachments if their workbook update fails. |
| [ui.py](ui.py) · [app.py](app.py) | Present the seven workflow views, downloads and dispatch actions. |

## Internship report

[Read the Quality Engineering Internship Report · Portfolio Edition (PDF)](docs/reports/pce-internship-report-public.pdf). It covers QC and QA practices, harness and PCB work, the original dashboard prototype and engineering lessons. The workbook, screenshots and fixtures in this repository belong to the separate synthetic demonstration.

## Verification

```bash
.venv/bin/python -m pytest -q
sha256sum -c MANIFEST.sha256
```

The automated suite passed **30 tests** on Linux with Python 3.12. The Chromium run covered all seven views, KPI drill-down, PDF/Excel/CSV downloads and dispatch hold, close and reopen. [Verification details](docs/verification.md) and [file checksums](MANIFEST.sha256) are available in the repository.

The demo is designed for a trusted local operator. Windows and desktop Excel compatibility are pending. The historical company archive, records and workplace images are maintained privately. The repository does not declare a software license.

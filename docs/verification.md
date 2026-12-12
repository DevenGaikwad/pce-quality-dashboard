# Demo verification · 12 December 2026

| Check | Environment and result |
| --- | --- |
| Dependency consistency | Python 3.12.16 on Linux, exact requirements snapshot, `pip check` passed |
| Automated tests | 30 passed, including 23 data/storage tests and seven Streamlit AppTest page runs |
| Chromium browser | Chromium 158.0.8127.0, seven workflow paths, 14 indicators, five project rows and one ETT reminder, PDF/XLSX/CSV downloads and hold/close/reopen |
| Fixture isolation | Independent fictional names, IDs, eight visible Excel worksheets and generated demo PDF attachments |
| Desktop Excel and Windows | Pending a test with Windows and desktop Excel |

The eight screenshots show the running synthetic version in 1440-pixel-wide Chromium viewports. Taller captures show the complete drill-down, document and inspection controls. The dispatch pair records DEMO-102 on hold and DEMO-101 ready for clearance. Reproduce the backend and AppTest runs with `python -m pytest -q` in the installed environment. AppTest checks the page functions. The Chromium run exercised the actual Streamlit navigation and local download flows.

## Original archive

The original attached ZIP was preserved privately. Its CRC and 179 declared member hashes matched. Its 19 historical backend tests were replayed separately on Linux/Python 3.12.16. Those results and the synthetic demonstration have independent scope. The original remained outside the public repository and was not promoted to a production release.

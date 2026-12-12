"""Fictional fixture specified independently of any private workbook."""
from datetime import timedelta
from quality import SCHEMAS


def sample(on):
    rows = {
        "Projects": [
            ("DEMO-101", "Bench supply assembly", "Demo Lab North", "Open"),
            ("DEMO-102", "Environmental sensor carrier", "Example Test Center", "Open"),
            ("DEMO-103", "Low-voltage test board", "Demo Lab West", "Open"),
            ("DEMO-104", "Passive adapter", "Example Workshop", "Open"),
            ("DEMO-105", "Interface board", "Demo Lab South", "Closed"),
        ],
        "Documents": [
            ("DOC-101", "DEMO-101", "Fictional inspection certificate", "YES", "YES", ""),
            ("DOC-102", "DEMO-102", "Assembly inspection note", "YES", "NO", ""),
            ("DOC-103", "DEMO-103", "Inspection request", "YES", "YES", ""),
            ("DOC-104", "DEMO-104", "Optional packaging sheet", "NO", "NO", ""),
            ("DOC-105", "DEMO-105", "Final evidence record", "YES", "YES", ""),
        ],
        "Approvals": [
            ("AP-101", "DEMO-101", "Example Agency A", "YES", "YES"),
            ("AP-102", "DEMO-102", "Example Agency A", "YES", "NO"),
            ("AP-103", "DEMO-103", "Example Agency B", "YES", "NO"),
            ("AP-104", "DEMO-103", "Example Agency C", "YES", "YES"),
            ("AP-105", "DEMO-104", "Demo Review", "NO", "NO"),
        ],
        "Inspections": [
            ("IN-101", "DEMO-101", "Final", "YES", "YES"),
            ("IN-102", "DEMO-102", "Incoming", "YES", "YES"),
            ("IN-103", "DEMO-102", "In-process", "YES", "NO"),
            ("IN-104", "DEMO-103", "Final", "YES", "YES"),
            ("IN-105", "DEMO-105", "Final", "YES", "YES"),
        ],
        "Type Tests": [
            ("TT-101", "DEMO-101", "ETT", "YES", "YES", on + timedelta(days=10)),
            ("TT-102", "DEMO-103", "ETT", "YES", "NO", on + timedelta(days=21)),
            ("TT-103", "DEMO-103", "EMI/EMC", "YES", "NO", on - timedelta(days=1)),
            ("TT-104", "DEMO-104", "EMI/EMC", "NO", "NO", None),
            ("TT-105", "DEMO-102", "EMI/EMC", "YES", "NO", on + timedelta(days=30)),
        ],
        "Dispatch": [
            ("DEMO-101", "Pending", None), ("DEMO-102", "Pending", None),
            ("DEMO-103", "Pending", None), ("DEMO-104", "Pending", None),
            ("DEMO-105", "Ready", None),
        ],
        "Corrective Actions": [
            ("CA-101", "DEMO-102", "CAPA", "Open"),
            ("NC-101", "DEMO-103", "NCR", "Open"),
            ("MN-101", "DEMO-103", "MNC", "Open"),
            ("NC-102", "DEMO-105", "NCR", "Closed"),
        ],
    }
    return {sheet: [dict(zip(headers, entry, strict=True)) for entry in rows[sheet]] for sheet, headers in SCHEMAS.items()}

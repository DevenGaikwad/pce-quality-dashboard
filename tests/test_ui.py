import pytest
from streamlit.testing.v1 import AppTest

from ui import home, projects, documents, approvals, inspection, dispatch, reports


@pytest.mark.parametrize(("page", "title"), [
    (home, "Quality Department Main Dashboard"),
    (projects, "Quality Department – Project Workflow"),
    (documents, "Required Documents Dashboard"),
    (approvals, "Third-Party Approval and Inspection"),
    (inspection, "Inspection and Testing Workflow"),
    (dispatch, "Dispatch Clearance Dashboard"),
    (reports, "Reports and Exports"),
])
def test_page_renders_with_fictional_data(monkeypatch, tmp_path, page, title):
    monkeypatch.setenv("PCE_DEMO_DATA", str(tmp_path))
    # Call through an import so AppTest executes the page with its normal globals.
    app = AppTest.from_string(f"from ui import {page.__name__}\n{page.__name__}()")
    app.run(timeout=12)
    assert not app.exception
    assert app.header[0].value == title
    assert any("Synthetic demonstration" in block.value for block in app.caption)
    if page is home:
        assert len(app.metric) == 14
        assert [m.value for m in app.metric][:4] == ["5", "4", "1", "4"]

import streamlit as st

st.set_page_config(page_title="Quality Workflow Demo", page_icon="📋", layout="wide")

from ui import home, projects, documents, approvals, inspection, dispatch, reports

routes = [
    st.Page(home, title="Main Dashboard", icon=":material/dashboard:", default=True),
    st.Page(projects, title="Project Workflow", url_path="projects", icon=":material/account_tree:"),
    st.Page(documents, title="Required Documents", url_path="documents", icon=":material/folder_open:"),
    st.Page(approvals, title="Third-Party Approvals", url_path="approvals", icon=":material/fact_check:"),
    st.Page(inspection, title="Inspection & Testing", url_path="inspection", icon=":material/science:"),
    st.Page(dispatch, title="Dispatch Clearance", url_path="dispatch", icon=":material/local_shipping:"),
    st.Page(reports, title="Reports and Exports", url_path="reports", icon=":material/insights:"),
]
st.navigation(routes).run()

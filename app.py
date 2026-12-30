"""
Streamlit frontend for the Hostel Complaint Register.
Student: Ojus Rajpal | USN: 1TD25CS192 | Course: 1BCSK307
Communicates exclusively with the FastAPI REST API backend (no direct SQLite calls).
"""

import pandas as pd
import requests
import streamlit as st

API_BASE_URL = "http://127.0.0.1:8000"

CATEGORIES = [
    "Electrical",
    "Plumbing",
    "Housekeeping",
    "Wi-Fi / Internet",
    "Furniture",
    "Security",
    "Mess / Food",
    "Other",
]
STATUSES = ["Open", "In Progress", "Resolved"]

st.set_page_config(page_title="Hostel Complaint Register", page_icon="🏨", layout="wide")


def api_error_message(response: requests.Response) -> str:
    try:
        data = response.json()
        detail = data.get("detail")
        if isinstance(detail, list):
            return "; ".join(
                err.get("msg", str(err)) if isinstance(err, dict) else str(err)
                for err in detail
            )
        if detail:
            return str(detail)
    except requests.exceptions.JSONDecodeError:
        pass
    return f"Request failed with status {response.status_code}."


def fetch_summary():
    resp = requests.get(f"{API_BASE_URL}/summary", timeout=5)
    resp.raise_for_status()
    return resp.json()


def fetch_complaints(search: str = "", status_filter: str = "All", category_filter: str = "All"):
    params = {}
    if search.strip():
        params["search"] = search.strip()
    if status_filter != "All":
        params["status"] = status_filter
    if category_filter != "All":
        params["category"] = category_filter
    resp = requests.get(f"{API_BASE_URL}/complaints", params=params, timeout=5)
    resp.raise_for_status()
    return resp.json()


st.title("🏨 Hostel Complaint Register")
st.caption("Ojus Rajpal · USN: 1TD25CS192 · Skill Lab – AI Assisted Software Development (1BCSK307)")

try:
    summary = fetch_summary()
except requests.exceptions.ConnectionError:
    st.error(
        "Cannot connect to the FastAPI backend at `http://127.0.0.1:8000`. "
        "Start it first with: `uvicorn backend:app --reload`"
    )
    st.stop()
except Exception as exc:
    st.error(f"Unexpected error contacting backend: {exc}")
    st.stop()

# Summary Dashboard Metrics
col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Complaints", summary["total"])
col2.metric("Open", summary["open"])
col3.metric("In Progress", summary["in_progress"])
col4.metric("Resolved", summary["resolved"])

st.divider()

tab_view, tab_add, tab_manage = st.tabs(
    ["📋 View & Search Complaints", "➕ Add New Complaint", "✏️ Edit / Delete Complaint"]
)

# TAB 1: View, Search & Filter
with tab_view:
    st.subheader("All Hostel Complaints")
    fcol1, fcol2, fcol3 = st.columns([2, 1, 1])
    search_query = fcol1.text_input("Search (Student, Room, Category, Description)", "")
    status_choice = fcol2.selectbox("Filter by Status", ["All"] + STATUSES)
    category_choice = fcol3.selectbox("Filter by Category", ["All"] + CATEGORIES)

    try:
        records = fetch_complaints(search_query, status_choice, category_choice)
    except requests.RequestException as exc:
        st.error(f"Failed to load complaints: {exc}")
        records = []

    if records:
        df = pd.DataFrame(records)[
            [
                "id",
                "student_name",
                "room_no",
                "category",
                "description",
                "status",
                "resolution_note",
                "created_at",
                "updated_at",
            ]
        ]
        df.columns = [
            "ID",
            "Student Name",
            "Room No",
            "Category",
            "Description",
            "Status",
            "Resolution Note",
            "Created At",
            "Updated At",
        ]
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("No complaints match the current criteria.")

# TAB 2: Add New Complaint
with tab_add:
    st.subheader("Log a New Complaint")
    with st.form("add_complaint_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        student_name = c1.text_input("Student Name *", placeholder="e.g., Ojus Rajpal")
        room_no = c2.text_input("Room No *", placeholder="e.g., B-305")
        category = st.selectbox("Category *", CATEGORIES)
        description = st.text_area("Description *", placeholder="Describe the issue clearly (at least 5 characters)")
        submitted = st.form_submit_button("Submit Complaint", type="primary")

    if submitted:
        if not student_name.strip() or not room_no.strip() or not description.strip():
            st.error("Student Name, Room No, and Description are mandatory fields.")
        else:
            payload = {
                "student_name": student_name.strip(),
                "room_no": room_no.strip(),
                "category": category,
                "description": description.strip(),
            }
            try:
                resp = requests.post(f"{API_BASE_URL}/complaints", json=payload, timeout=5)
                if resp.status_code == 201:
                    st.success(f"Complaint #{resp.json()['id']} submitted successfully!")
                    st.rerun()
                else:
                    st.error(api_error_message(resp))
            except requests.RequestException as exc:
                st.error(f"Could not submit the complaint because the API request failed: {exc}")

# TAB 3: Edit / Delete Complaint
with tab_manage:
    st.subheader("Update Status, Edit Details, or Delete")
    try:
        all_records = fetch_complaints()
    except requests.RequestException as exc:
        st.error(f"Failed to load complaints for management: {exc}")
        all_records = []

    if not all_records:
        st.info("No complaints available to manage yet.")
    else:
        options = {
            f"#{r['id']} — {r['student_name']} (Room {r['room_no']}, {r['status']})": r
            for r in all_records
        }
        selected_label = st.selectbox("Select a Complaint", list(options.keys()))
        selected = options[selected_label]

        with st.form("edit_complaint_form"):
            ec1, ec2 = st.columns(2)
            edit_name = ec1.text_input("Student Name *", value=selected["student_name"])
            edit_room = ec2.text_input("Room No *", value=selected["room_no"])
            ec3, ec4 = st.columns(2)
            edit_category = ec3.selectbox(
                "Category *",
                CATEGORIES,
                index=CATEGORIES.index(selected["category"]) if selected["category"] in CATEGORIES else 0,
            )
            edit_status = ec4.selectbox(
                "Status *",
                STATUSES,
                index=STATUSES.index(selected["status"]) if selected["status"] in STATUSES else 0,
            )
            edit_desc = st.text_area("Description *", value=selected["description"])
            edit_resolution = st.text_area(
                "Resolution Note (Required to mark as Resolved)",
                value=selected.get("resolution_note", ""),
                placeholder="Explain how the issue was resolved...",
            )
            save_btn = st.form_submit_button("Save Changes", type="primary")

        if save_btn:
            if edit_status == "Resolved" and not edit_resolution.strip():
                st.error("A resolution note is required before marking a complaint as Resolved.")
            else:
                payload = {
                    "student_name": edit_name.strip(),
                    "room_no": edit_room.strip(),
                    "category": edit_category,
                    "description": edit_desc.strip(),
                    "status": edit_status,
                    "resolution_note": edit_resolution.strip(),
                }
                try:
                    resp = requests.put(
                        f"{API_BASE_URL}/complaints/{selected['id']}",
                        json=payload,
                        timeout=5,
                    )
                    if resp.status_code == 200:
                        st.success(f"Complaint #{selected['id']} updated successfully!")
                        st.rerun()
                    else:
                        st.error(api_error_message(resp))
                except requests.RequestException as exc:
                    st.error(f"Could not update the complaint because the API request failed: {exc}")

        st.markdown("---")
        st.warning(f"Danger Zone: Permanently delete complaint #{selected['id']}")
        if st.button(f"Delete Complaint #{selected['id']}", type="secondary"):
            try:
                resp = requests.delete(
                    f"{API_BASE_URL}/complaints/{selected['id']}",
                    timeout=5,
                )
                if resp.status_code == 200:
                    st.success(f"Complaint #{selected['id']} deleted.")
                    st.rerun()
                else:
                    st.error(api_error_message(resp))
            except requests.RequestException as exc:
                st.error(f"Could not delete the complaint because the API request failed: {exc}")

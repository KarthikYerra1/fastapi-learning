"""
STREAMLIT UI FOR THE STUDENT API - learning notes
==================================================

What is Streamlit?
    A Python library for building web pages with only Python.
    No HTML, CSS or JavaScript: st.title(), st.button(), st.dataframe() ...
    each call draws one thing on the page, top to bottom.

How Streamlit runs your script:
    Every time the user clicks a button or changes a widget, Streamlit runs
    this WHOLE file again from the top. Values that must survive between
    runs are kept in `st.session_state` (a dict that Streamlit remembers).

How this app talks to FastAPI:
    Streamlit is a separate program. It calls the FastAPI routes in main1.py
    over HTTP with the `requests` library, exactly like a browser would.
    So BOTH programs must be running, in two terminals:

        Terminal 1:  uvicorn main1:app --reload        (the API, port 8000)
        Terminal 2:  streamlit run streamlit_app.py    (the UI, port 8501)

    Then open http://localhost:8501

Install (once, inside the virtual environment):
    pip install streamlit requests

Endpoints used:
    GET  /  /hello  /health          -> header and sidebar
    GET  /students                   -> summary cards, dropdowns, "everything" view
    GET  /paginated  /sort  /page    -> Browse tab
    GET  /filter                     -> Filter tab
    GET  /students/{id}              -> Find tab
    POST /create                     -> Add tab
    PUT  /update/{id}                -> Edit tab
    DELETE /delete/{id}              -> Delete tab
"""

import pandas as pd
import requests
import streamlit as st


# ---------------------------------------------------------------------------
# 1. PAGE SETUP
# ---------------------------------------------------------------------------
# set_page_config must be the first Streamlit call in the script.
# layout="wide" uses the full width of the browser window.
st.set_page_config(page_title="Student Manager", page_icon="🎓", layout="wide")

# Sidebar: anything written as st.sidebar.<widget> appears in the left panel.
API_URL = st.sidebar.text_input("API address", "http://127.0.0.1:8000").rstrip("/")

# Every API call made during this run of the script (shown in the sidebar at the end).
# A normal list is fine here: it is meant to start empty on every run.
calls_this_run = []


# ---------------------------------------------------------------------------
# 2. ONE HELPER FOR EVERY API CALL
# ---------------------------------------------------------------------------
# requests.request(method, url, params=..., json=...)
#   params -> query parameters, added after "?" in the URL
#   json   -> the request body, sent as JSON (used by POST and PUT)
# It returns a Response object:
#   response.status_code -> 200, 404, 422 ...
#   response.ok          -> True when the status code is below 400
#   response.json()      -> the body turned into Python dicts/lists
#
# The helper returns (ok, data). When ok is False, data is an error message,
# or a list of field errors for a 422.
def call_api(method, path, params=None, body=None):
    try:
        response = requests.request(method, API_URL + path, params=params, json=body, timeout=5)
    except requests.exceptions.ConnectionError:
        return False, f"Cannot reach the API at {API_URL}. Is uvicorn running?"

    # Remember every call, so the sidebar can list them.
    calls_this_run.append(f"{response.status_code}  {method} {response.url.replace(API_URL, '')}")

    # FastAPI sends JSON. A crash (500) may send plain text instead.
    try:
        data = response.json()
    except ValueError:
        data = response.text

    if response.ok:
        return True, data
    return False, error_message(response.status_code, data)


# FastAPI error shapes:
#   HTTPException -> {"detail": "Student Not Found"}
#   422           -> {"detail": [{"loc": ["body", "age"], "msg": "..."}, ...]}
def error_message(status_code, data):
    if isinstance(data, dict) and isinstance(data.get("detail"), str):
        return data["detail"]
    if isinstance(data, dict) and isinstance(data.get("detail"), list):
        # One line per bad field, e.g. "age: Input should be greater than or equal to 18"
        return [f"{'.'.join(str(p) for p in d['loc'][1:])}: {d['msg']}" for d in data["detail"]]
    if status_code == 500:
        return "Server error (500). Check the uvicorn terminal for details."
    return f"Request failed ({status_code})"


# Shows an error from call_api: a single message, or a list of field errors.
def show_error(error):
    if isinstance(error, list):
        st.error("The API rejected the data:\n\n" + "\n".join(f"- {line}" for line in error))
    else:
        st.error(error)


# ---------------------------------------------------------------------------
# 3. SHOWING STUDENTS AS A TABLE
# ---------------------------------------------------------------------------
# Column order for the table.
COLUMNS = ["id", "name", "studentId", "email", "gender", "course", "department",
           "year", "age", "marks", "grade", "attendance", "status", "city"]

# A pandas DataFrame is a table: rows and named columns.
# st.dataframe draws it with sorting and scrolling built in.
# column_config changes how a column looks, e.g. attendance as a progress bar.
def show_students(students):
    if not students:
        st.info("No students found.")
        return
    table = pd.DataFrame(students)
    table = table[[c for c in COLUMNS if c in table.columns]]
    st.dataframe(
        table,
        hide_index=True,
        width="stretch",
        column_config={
            "studentId": "Student ID",
            "attendance": st.column_config.ProgressColumn(
                "Attendance", min_value=0, max_value=100, format="%d%%"
            ),
            "marks": st.column_config.NumberColumn("Marks"),
        },
    )


# ---------------------------------------------------------------------------
# 4. MESSAGES THAT SURVIVE A RERUN
# ---------------------------------------------------------------------------
# After a create/update/delete we call st.rerun() so every table reloads.
# A message drawn before st.rerun() would disappear, so we park it in
# session_state and show it at the top of the next run.
def flash(message):
    st.session_state["flash"] = message


if "flash" in st.session_state:
    st.success(st.session_state.pop("flash"))


# ---------------------------------------------------------------------------
# 5. HEADER AND SIDEBAR: GET /, GET /hello, GET /health
# ---------------------------------------------------------------------------
st.title("🎓 Student Manager")

ok, hello = call_api("GET", "/hello")
st.caption(hello["message"] if ok else "Start the API first: uvicorn main1:app --reload")

ok_health, health = call_api("GET", "/health")
if ok_health:
    st.sidebar.success(f"API status: {health['status']}")
else:
    st.sidebar.error("API offline")

ok_root, root = call_api("GET", "/")
if ok_root:
    st.sidebar.caption(f"GET / says: {root['message']}")

# Stop here if the API is not running: nothing below can work without it.
if not ok_health:
    st.error(health)
    st.stop()


# ---------------------------------------------------------------------------
# 6. SUMMARY CARDS: GET /students
# ---------------------------------------------------------------------------
ok, all_students = call_api("GET", "/students")
if not ok:
    show_error(all_students)
    st.stop()

# st.columns(4) splits the row into 4 equal parts; st.metric draws a number card.
card1, card2, card3, card4 = st.columns(4)
card1.metric("Total students", len(all_students))
if all_students:
    top = max(all_students, key=lambda s: s["marks"])
    card2.metric("Average marks", f"{sum(s['marks'] for s in all_students) / len(all_students):.1f}")
    # The name goes in the small "delta" line; delta_arrow="off" hides its arrow.
    card3.metric("Top scorer", top["marks"], top["name"], delta_color="off", delta_arrow="off")
    card4.metric("Average attendance", f"{sum(s['attendance'] for s in all_students) / len(all_students):.1f}%")

# Values for the dropdowns further down.
courses = sorted({s["course"] for s in all_students})
departments = sorted({s["department"] for s in all_students})
cities = sorted({s["city"] for s in all_students})


# ---------------------------------------------------------------------------
# 7. TABS
# ---------------------------------------------------------------------------
# st.tabs returns one container per tab. Code inside `with tab:` draws in that tab.
browse_tab, filter_tab, find_tab, add_tab, edit_tab, delete_tab = st.tabs(
    ["📋 Browse", "🔎 Filter by course", "🆔 Find by ID", "➕ Add", "✏️ Edit", "🗑️ Delete"]
)


# ----- Browse: /paginated, /sort, /page, /students -------------------------
with browse_tab:
    endpoint = st.radio(
        "Endpoint",
        ["/paginated", "/sort", "/page", "/students"],
        horizontal=True,
        help="/paginated = sort + pages, /sort = sort only, /page = pages only, /students = everything",
    )

    uses_sort = endpoint in ("/paginated", "/sort")
    uses_pages = endpoint in ("/paginated", "/page")

    c1, c2, c3, c4 = st.columns(4)
    sort_by = c1.selectbox("Sort by", ["name", "marks", "age"], disabled=not uses_sort)
    order = c2.selectbox("Order", ["asc", "desc"], disabled=not uses_sort)
    limit = c3.selectbox("Per page", [5, 10, 20, 50], index=1, disabled=not uses_pages)
    total_pages = max(1, -(-len(all_students) // limit))  # -(-a // b) rounds a division UP
    page = c4.number_input("Page", min_value=1, max_value=total_pages, value=1, disabled=not uses_pages)

    # Build the query parameters each endpoint expects.
    # Note: /paginated calls the order "order_by", /sort calls it "order".
    if endpoint == "/paginated":
        params = {"sort_by": sort_by, "order_by": order, "page": page, "limit": limit}
    elif endpoint == "/sort":
        params = {"sort_by": sort_by, "order": order}
    elif endpoint == "/page":
        params = {"page": page, "limit": limit}
    else:
        params = None

    ok, result = call_api("GET", endpoint, params=params)
    if ok:
        if uses_pages:
            st.caption(f"Page {page} of {total_pages} · {len(all_students)} students")
        show_students(result)
    else:
        show_error(result)


# ----- Filter: GET /filter?course=... ---------------------------------------
with filter_tab:
    course = st.selectbox("Course", ["All courses"] + courses)
    params = None if course == "All courses" else {"course": course}
    ok, result = call_api("GET", "/filter", params=params)
    if ok:
        show_students(result)
    else:
        show_error(result)


# ----- Find: GET /students/{id} ---------------------------------------------
with find_tab:
    student_id = st.number_input("Student ID", min_value=1, step=1, value=1)
    ok, result = call_api("GET", f"/students/{student_id}")
    if ok:
        show_students([result])
    else:
        show_error(result)  # e.g. 404 "Student Not Found"


# ---------------------------------------------------------------------------
# 8. FORM FIELDS SHARED BY ADD AND EDIT
# ---------------------------------------------------------------------------
# st.form groups widgets: nothing is sent until the submit button is pressed,
# so the script does not rerun on every keystroke.
# `key_prefix` gives each widget a unique key; Streamlit needs unique keys
# when the same kind of widget appears more than once on a page.
# `student` holds the current values when editing, or None when adding.
def pick(options, value):
    return options.index(value) if value in options else 0


def student_fields(key_prefix, student=None):
    s = student or {}
    left, right = st.columns(2)
    values = {
        "name": left.text_input("Name (letters and spaces)", s.get("name", ""), key=f"{key_prefix}_name"),
        "email": right.text_input("Email", s.get("email", ""), key=f"{key_prefix}_email"),
        "gender": left.selectbox("Gender", ["Male", "Female", "Other"],
                                 index=pick(["Male", "Female", "Other"], s.get("gender")), key=f"{key_prefix}_gender"),
        "age": right.number_input("Age (18-60)", 18, 60, s.get("age", 18), key=f"{key_prefix}_age"),
        # accept_new_options=True lets the user type a value that is not in the list.
        "course": left.selectbox("Course", courses, index=pick(courses, s.get("course")),
                                 accept_new_options=True, key=f"{key_prefix}_course"),
        "department": right.selectbox("Department", departments, index=pick(departments, s.get("department")),
                                      accept_new_options=True, key=f"{key_prefix}_department"),
        "year": left.number_input("Year of study", 1, None, s.get("year", 1), key=f"{key_prefix}_year"),
        "status": right.selectbox("Status", ["Active", "Inactive"],
                                  index=pick(["Active", "Inactive"], s.get("status")), key=f"{key_prefix}_status"),
        "marks": left.number_input("Marks (0-100)", 0, 100, s.get("marks", 0), key=f"{key_prefix}_marks"),
        "attendance": right.number_input("Attendance % (0-100)", 0, 100, s.get("attendance", 0), key=f"{key_prefix}_attendance"),
        "city": left.selectbox("City", cities, index=pick(cities, s.get("city")),
                               accept_new_options=True, key=f"{key_prefix}_city"),
    }
    return values


# ----- Add: POST /create ----------------------------------------------------
with add_tab:
    next_id = max((s["id"] for s in all_students), default=0) + 1
    with st.form("add_form"):
        left, right = st.columns(2)
        new_id = left.number_input("ID", 1, 10000, next_id)
        new_student_id = right.text_input("Student ID (5-10 characters)", f"STU{next_id:03d}")
        values = student_fields("add")
        submitted = st.form_submit_button("Create student", type="primary")

    if submitted:
        body = {"id": new_id, "studentId": new_student_id, **values}
        ok, result = call_api("POST", "/create", body=body)
        if ok:
            flash(f"{result['message']} (ID {new_id})")
            st.rerun()
        else:
            show_error(result)


# ----- Edit: PUT /update/{id} -----------------------------------------------
with edit_tab:
    if not all_students:
        st.info("No students to edit.")
    else:
        # format_func controls the text shown for each option in the dropdown.
        chosen = st.selectbox(
            "Student to edit",
            all_students,
            format_func=lambda s: f"{s['id']} - {s['name']}",
            key="edit_pick",
        )
        st.caption("ID and Student ID cannot be changed. Only the fields you change are sent.")

        # The key includes the id, so the form refills when another student is picked.
        with st.form(f"edit_form_{chosen['id']}"):
            values = student_fields(f"edit_{chosen['id']}", chosen)
            submitted = st.form_submit_button("Save changes", type="primary")

        if submitted:
            # StudentUpdate has every field optional, so send only what changed.
            changes = {k: v for k, v in values.items() if v != chosen.get(k)}
            if not changes:
                st.info("Nothing changed.")
            else:
                ok, result = call_api("PUT", f"/update/{chosen['id']}", body=changes)
                if ok:
                    flash(f"{result['message']}: {', '.join(changes)}")
                    st.rerun()
                else:
                    show_error(result)


# ----- Delete: DELETE /delete/{id} ------------------------------------------
with delete_tab:
    if not all_students:
        st.info("No students to delete.")
    else:
        chosen = st.selectbox(
            "Student to delete",
            all_students,
            format_func=lambda s: f"{s['id']} - {s['name']}",
            key="delete_pick",
        )
        show_students([chosen])

        # A checkbox as a safety catch: the button stays disabled until it is ticked.
        sure = st.checkbox(f"Yes, delete {chosen['name']}. This cannot be undone.", key=f"sure_{chosen['id']}")
        if st.button("Delete student", type="primary", disabled=not sure):
            ok, result = call_api("DELETE", f"/delete/{chosen['id']}")
            if ok:
                flash(f"{result['message']}: {chosen['name']} (ID {chosen['id']})")
                st.rerun()
            else:
                show_error(result)


# ---------------------------------------------------------------------------
# 9. API CALLS IN THIS RUN (sidebar)
# ---------------------------------------------------------------------------
# st.tabs only HIDES the other tabs; the code of every tab runs on every run.
# So one click makes the calls of all tabs, and this list shows all of them.
# Drawn last, so the list is complete.
st.sidebar.markdown("**API calls in this run**")
st.sidebar.code("\n".join(calls_this_run) or "-", language=None)

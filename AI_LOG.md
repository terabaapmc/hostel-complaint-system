# AI-Assisted Development Log

**Project:** Hostel Complaint Register  
**Student:** Ojus Rajpal (`1TD25CS192`)  

| # | Stage | Prompt Summary | AI Output / Issue Identified | Fix / Verification |
|---|-------|----------------|------------------------------|--------------------|
| 1 | Architecture | Design FastAPI + SQLite + Streamlit folder structure for Hostel Complaint Register. | Suggested direct `sqlite3` imports inside `app.py`. | Refactored so **all** database operations live exclusively in `backend.py` and Streamlit communicates only via `requests`. |
| 2 | Validation | Add Pydantic v2 models enforcing non-empty fields and resolution note rule. | Initial snippet used deprecated Pydantic v1 `@validator` decorator. | Upgraded to Pydantic v2 `@field_validator` with `@classmethod` and enforced the resolution-note business rule against the merged DB state in `PUT /complaints/{id}`. |
| 3 | API & Search | Implement search and filter query parameters for complaints. | Initial filter had case-sensitive exact matching on `status` and missed `description` in keyword search. | Updated SQL query to use `LIKE` across `student_name`, `room_no`, `category`, and `description`, plus typed `StatusEnum` / `CategoryEnum` filters. |
| 4 | UI/UX | Build Streamlit dashboard with tabs for View/Search, Add, and Edit/Delete. | `st.dataframe` showed raw snake_case DB column names and didn't clear the form on submit. | Renamed display columns cleanly, enabled `clear_on_submit=True`, and added `st.rerun()` after create/update/delete. |

# Hostel Complaint Register

**Student:** Ojus Rajpal  
**USN:** `1TD25CS192`  
**Course:** Skill Lab – AI Assisted Software Development (`1BCSK307`)  
**Institution:** BMS Institute of Technology and Management, Bengaluru  
**GitHub Repository:** https://github.com/terabaapmc/hostel-complaint-system

## Features
1. **Add Complaint** with Student Name, Room No, Category, and Description.
2. **View All Complaints** in a clean, tabular format.
3. **Edit & Delete** complaints with instant API sync.
4. **Search & Filter** by keyword (name, room, category, description), status, or category.
5. **Status Tracking** (`Open`, `In Progress`, `Resolved`) with strict business rule: a complaint can be closed (`Resolved`) **only after a resolution note is added**.
6. **Summary Dashboard** showing live counts of Total, Open, In Progress, and Resolved complaints.

## Tech Stack
- **Frontend:** Streamlit
- **Backend:** FastAPI (REST API)
- **Database:** SQLite (`complaints.db`)
- **Validation:** Pydantic v2
- **Version Control:** Git & GitHub

## Quick Start

```bash
# 1. Create and activate virtual environment
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Start the FastAPI backend (Terminal 1)
uvicorn backend:app --reload

# 4. Start the Streamlit frontend (Terminal 2)
streamlit run app.py
```

- **Frontend UI:** `http://localhost:8501`
- **Swagger API Docs:** `http://127.0.0.1:8000/docs`
- The backend creates `complaints.db` beside `backend.py` on first start; complaint data persists across restarts.

## Run Tests

```bash
python -m unittest discover -s tests -v
```

## API Endpoints
| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Health check |
| `POST` | `/complaints` | Create a new complaint |
| `GET` | `/complaints` | List / search / filter complaints |
| `GET` | `/complaints/{id}` | Get a single complaint by ID |
| `PUT` | `/complaints/{id}` | Update complaint details, status, or resolution note |
| `DELETE` | `/complaints/{id}` | Delete a complaint |
| `GET` | `/summary` | Get dashboard counts by status |

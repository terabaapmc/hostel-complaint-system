"""
FastAPI REST API backend for the Hostel Complaint Register.
Student: Ojus Rajpal | USN: 1TD25CS192 | Course: 1BCSK307
All database operations on complaints.db are performed exclusively through this API.
"""

from contextlib import contextmanager
from datetime import datetime
from enum import Enum
from pathlib import Path
import sqlite3
from typing import Iterator, List, Optional

from fastapi import FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

DB_PATH = Path(__file__).resolve().with_name("complaints.db")

app = FastAPI(
    title="Hostel Complaint Register API",
    description="REST API backend for managing hostel complaints with SQLite persistence and strict validation.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class CategoryEnum(str, Enum):
    electrical = "Electrical"
    plumbing = "Plumbing"
    housekeeping = "Housekeeping"
    wifi = "Wi-Fi / Internet"
    furniture = "Furniture"
    security = "Security"
    mess = "Mess / Food"
    other = "Other"


class StatusEnum(str, Enum):
    open = "Open"
    in_progress = "In Progress"
    resolved = "Resolved"


@contextmanager
def get_db_connection() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def init_db() -> None:
    with get_db_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS complaints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_name TEXT NOT NULL,
                room_no TEXT NOT NULL,
                category TEXT NOT NULL,
                description TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Open',
                resolution_note TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


init_db()


class ComplaintCreate(BaseModel):
    student_name: str = Field(..., min_length=2, max_length=100, description="Full name of the student")
    room_no: str = Field(..., min_length=1, max_length=20, description="Hostel room number (e.g., A-204)")
    category: CategoryEnum = Field(..., description="Complaint category")
    description: str = Field(..., min_length=5, max_length=1000, description="Detailed complaint description")

    @field_validator("student_name", "room_no", "description", mode="before")
    @classmethod
    def strip_whitespace(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class ComplaintUpdate(BaseModel):
    student_name: Optional[str] = Field(None, min_length=2, max_length=100)
    room_no: Optional[str] = Field(None, min_length=1, max_length=20)
    category: Optional[CategoryEnum] = None
    description: Optional[str] = Field(None, min_length=5, max_length=1000)
    status: Optional[StatusEnum] = None
    resolution_note: Optional[str] = Field(None, max_length=1000)

    @field_validator("student_name", "room_no", "description", mode="before")
    @classmethod
    def strip_optional_whitespace(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class ComplaintResponse(BaseModel):
    id: int
    student_name: str
    room_no: str
    category: str
    description: str
    status: str
    resolution_note: str
    created_at: str
    updated_at: str


class SummaryResponse(BaseModel):
    total: int
    open: int
    in_progress: int
    resolved: int


@app.get("/", tags=["Health"])
def health_check():
    return {"status": "ok", "service": "Hostel Complaint Register API"}


@app.post(
    "/complaints",
    response_model=ComplaintResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Complaints"],
)
def create_complaint(payload: ComplaintCreate):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_db_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO complaints (student_name, room_no, category, description, status, resolution_note, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.student_name,
                payload.room_no,
                payload.category.value,
                payload.description,
                StatusEnum.open.value,
                "",
                now,
                now,
            ),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM complaints WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return dict(row)


@app.get("/complaints", response_model=List[ComplaintResponse], tags=["Complaints"])
def list_complaints(
    search: Optional[str] = Query(None, description="Search by student name, room no, category, or description"),
    status_filter: Optional[StatusEnum] = Query(None, alias="status", description="Filter by complaint status"),
    category: Optional[CategoryEnum] = Query(None, description="Filter by complaint category"),
):
    query = "SELECT * FROM complaints WHERE 1=1"
    params = []

    if search and search.strip():
        like = f"%{search.strip()}%"
        query += " AND (student_name LIKE ? OR room_no LIKE ? OR category LIKE ? OR description LIKE ?)"
        params.extend([like, like, like, like])

    if status_filter is not None:
        query += " AND status = ?"
        params.append(status_filter.value)

    if category is not None:
        query += " AND category = ?"
        params.append(category.value)

    query += " ORDER BY id DESC"

    with get_db_connection() as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


@app.get("/complaints/{complaint_id}", response_model=ComplaintResponse, tags=["Complaints"])
def get_complaint(complaint_id: int):
    with get_db_connection() as conn:
        row = conn.execute("SELECT * FROM complaints WHERE id = ?", (complaint_id,)).fetchone()
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Complaint with ID {complaint_id} not found.",
        )
    return dict(row)


@app.put("/complaints/{complaint_id}", response_model=ComplaintResponse, tags=["Complaints"])
def update_complaint(complaint_id: int, payload: ComplaintUpdate):
    with get_db_connection() as conn:
        existing = conn.execute("SELECT * FROM complaints WHERE id = ?", (complaint_id,)).fetchone()
        if not existing:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Complaint with ID {complaint_id} not found.",
            )

        new_student_name = payload.student_name if payload.student_name is not None else existing["student_name"]
        new_room_no = payload.room_no if payload.room_no is not None else existing["room_no"]
        new_category = payload.category.value if payload.category is not None else existing["category"]
        new_description = payload.description if payload.description is not None else existing["description"]
        new_status = payload.status.value if payload.status is not None else existing["status"]
        new_resolution_note = (
            payload.resolution_note.strip()
            if payload.resolution_note is not None
            else (existing["resolution_note"] or "")
        )

        # Business Rule: A complaint can be closed (Resolved) ONLY after a resolution note is added.
        if new_status == StatusEnum.resolved.value and not new_resolution_note:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Business rule violation: A resolution note is required before marking a complaint as Resolved.",
            )

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn.execute(
            """
            UPDATE complaints
            SET student_name = ?, room_no = ?, category = ?, description = ?,
                status = ?, resolution_note = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                new_student_name,
                new_room_no,
                new_category,
                new_description,
                new_status,
                new_resolution_note,
                now,
                complaint_id,
            ),
        )
        conn.commit()
        updated = conn.execute("SELECT * FROM complaints WHERE id = ?", (complaint_id,)).fetchone()
    return dict(updated)


@app.delete("/complaints/{complaint_id}", tags=["Complaints"])
def delete_complaint(complaint_id: int):
    with get_db_connection() as conn:
        existing = conn.execute("SELECT id FROM complaints WHERE id = ?", (complaint_id,)).fetchone()
        if not existing:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Complaint with ID {complaint_id} not found.",
            )
        conn.execute("DELETE FROM complaints WHERE id = ?", (complaint_id,))
        conn.commit()
    return {"message": f"Complaint #{complaint_id} deleted successfully."}


@app.get("/summary", response_model=SummaryResponse, tags=["Dashboard"])
def get_summary():
    with get_db_connection() as conn:
        rows = conn.execute("SELECT status, COUNT(*) as cnt FROM complaints GROUP BY status").fetchall()
    counts = {row["status"]: row["cnt"] for row in rows}
    open_count = counts.get(StatusEnum.open.value, 0)
    in_progress_count = counts.get(StatusEnum.in_progress.value, 0)
    resolved_count = counts.get(StatusEnum.resolved.value, 0)
    return SummaryResponse(
        total=open_count + in_progress_count + resolved_count,
        open=open_count,
        in_progress=in_progress_count,
        resolved=resolved_count,
    )

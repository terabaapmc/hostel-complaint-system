import tempfile
import unittest
from pathlib import Path

from fastapi import HTTPException
from pydantic import ValidationError

import backend


class BackendTests(unittest.TestCase):
    def setUp(self):
        self.original_db_path = backend.DB_PATH
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.addCleanup(setattr, backend, "DB_PATH", self.original_db_path)
        backend.DB_PATH = Path(self.temp_dir.name) / "complaints.db"
        backend.init_db()

    def create_complaint(self):
        return backend.create_complaint(
            backend.ComplaintCreate(
                student_name="Ada Student",
                room_no="B-305",
                category=backend.CategoryEnum.plumbing,
                description="The sink is leaking.",
            )
        )

    def test_whitespace_is_removed_before_minimum_length_validation(self):
        with self.assertRaises(ValidationError):
            backend.ComplaintCreate(
                student_name=" A ",
                room_no="B-305",
                category=backend.CategoryEnum.plumbing,
                description="Leaking",
            )

        complaint = backend.ComplaintCreate(
            student_name=" Ada Student ",
            room_no=" B-305 ",
            category=backend.CategoryEnum.plumbing,
            description=" The sink is leaking. ",
        )
        self.assertEqual(complaint.student_name, "Ada Student")
        self.assertEqual(complaint.room_no, "B-305")
        self.assertEqual(complaint.description, "The sink is leaking.")

    def test_resolved_complaint_requires_a_resolution_note(self):
        complaint = self.create_complaint()

        with self.assertRaises(HTTPException) as error:
            backend.update_complaint(
                complaint["id"],
                backend.ComplaintUpdate(status=backend.StatusEnum.resolved),
            )
        self.assertEqual(error.exception.status_code, 400)

        updated = backend.update_complaint(
            complaint["id"],
            backend.ComplaintUpdate(
                status=backend.StatusEnum.resolved,
                resolution_note=" Washer replaced ",
            ),
        )
        self.assertEqual(updated["resolution_note"], "Washer replaced")

    def test_database_connection_closes_after_context(self):
        database_path = backend.DB_PATH
        with backend.get_db_connection() as connection:
            connection.execute("SELECT 1")

        database_path.unlink()
        self.assertFalse(database_path.exists())


if __name__ == "__main__":
    unittest.main()

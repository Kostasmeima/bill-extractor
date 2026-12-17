"""Αποθηκεύει τους ελεγμένους λογαριασμούς σε τοπική βάση SQLite (ένα αρχείο)."""

import sqlite3
from contextlib import closing
from datetime import UTC, datetime

from pydantic import BaseModel

from app.schemas import BillExtraction

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS bills (
    id INTEGER PRIMARY KEY,
    saved_at TEXT NOT NULL,
    model TEXT NOT NULL,
    extracted TEXT NOT NULL,  -- τι διάβασε το μοντέλο (JSON)
    corrected TEXT NOT NULL   -- τι αποθήκευσε ο χρήστης (JSON)
)
"""


class SavedBill(BaseModel):
    id: int
    saved_at: datetime
    data: BillExtraction


def save_bill(path: str, model: str, extracted: BillExtraction, corrected: BillExtraction) -> int:
    with closing(sqlite3.connect(path)) as db, db:
        db.execute(CREATE_TABLE)
        cursor = db.execute(
            "INSERT INTO bills (saved_at, model, extracted, corrected) VALUES (?, ?, ?, ?)",
            (
                datetime.now(UTC).isoformat(timespec="seconds"),
                model,
                extracted.model_dump_json(),
                corrected.model_dump_json(),
            ),
        )
        return cursor.lastrowid


def list_bills(path: str) -> list[SavedBill]:
    """Οι αποθηκευμένοι λογαριασμοί, με τον πιο πρόσφατο πρώτο."""
    with closing(sqlite3.connect(path)) as db, db:
        db.execute(CREATE_TABLE)
        rows = db.execute("SELECT id, saved_at, corrected FROM bills ORDER BY id DESC").fetchall()
    return [
        SavedBill(id=id, saved_at=saved_at, data=BillExtraction.model_validate_json(corrected))
        for id, saved_at, corrected in rows
    ]

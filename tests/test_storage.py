import json
import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.main import app, settings
from tests.fakes import BILL


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    """Προσωρινή βάση, ώστε τα tests να μην αγγίζουν την πραγματική."""
    path = str(tmp_path / "test.db")
    monkeypatch.setattr(settings, "database_path", path)
    return path


def save(corrected=BILL, **options):
    body = {"model": "test-model", "extracted": BILL, "corrected": corrected} | options
    return TestClient(app).post("/bills", json=body)


def test_nothing_saved_yet(db_path):
    assert TestClient(app).get("/bills").json() == []


def test_saved_bills_are_listed_newest_first(db_path):
    save()
    save(BILL | {"account_holder": "ΔΕΥΤΕΡΟΣ ΠΕΛΑΤΗΣ"})
    bills = TestClient(app).get("/bills").json()
    assert [bill["data"]["account_holder"] for bill in bills] == [
        "ΔΕΥΤΕΡΟΣ ΠΕΛΑΤΗΣ",
        "ΔΟΚΙΜΑΣΤΙΚΟΣ ΠΕΛΑΤΗΣ",
    ]
    assert bills[1]["data"] == BILL


def test_original_answer_is_kept_next_to_the_correction(db_path):
    save(BILL | {"account_holder": "ΔΙΟΡΘΩΜΕΝΟΣ"})
    db = sqlite3.connect(db_path)
    model, extracted, corrected = db.execute(
        "SELECT model, extracted, corrected FROM bills"
    ).fetchone()
    db.close()
    assert model == "test-model"
    assert json.loads(extracted) == BILL
    assert json.loads(corrected)["account_holder"] == "ΔΙΟΡΘΩΜΕΝΟΣ"


def test_problems_need_confirmation(db_path):
    bad = BILL | {"supply_number": "123"}
    response = save(bad).json()
    assert response["id"] is None
    assert response["problems"].keys() == {"supply_number"}
    assert TestClient(app).get("/bills").json() == []

    assert save(bad, ignore_problems=True).json()["id"] == 1
    assert len(TestClient(app).get("/bills").json()) == 1

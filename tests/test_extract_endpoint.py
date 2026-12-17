import json

import httpx2
import pytest
from anthropic import Anthropic
from fastapi.testclient import TestClient

from app import main
from app.main import app, get_client
from tests.fakes import BILL, PNG, fake_client


@pytest.fixture
def use_client():
    """Αντικαθιστά τον πραγματικό πελάτη του API και τον επαναφέρει στο τέλος."""

    def use(client: Anthropic) -> TestClient:
        app.dependency_overrides[get_client] = lambda: client
        return TestClient(app)

    yield use
    app.dependency_overrides.clear()


def upload(web: TestClient, content: bytes):
    return web.post("/extract", files={"file": ("bill.png", content)})


def test_page_is_served():
    response = TestClient(app).get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_upload_returns_the_bill(use_client):
    response = upload(use_client(fake_client(json.dumps(BILL))), PNG)
    assert response.status_code == 200
    assert response.json()["data"] == BILL


def test_wrong_file_type(use_client):
    assert upload(use_client(fake_client("{}")), b"MZ exe").status_code == 415


def test_file_size_limit(use_client, monkeypatch):
    monkeypatch.setattr(main, "MAX_FILE_BYTES", len(PNG))
    web = use_client(fake_client(json.dumps(BILL)))
    assert upload(web, PNG).status_code == 200
    assert upload(web, PNG + b"x").status_code == 413


def test_incomplete_answer(use_client):
    web = use_client(fake_client(json.dumps(BILL), stop_reason="refusal"))
    assert upload(web, PNG).status_code == 502


@pytest.mark.parametrize(
    ("api_status", "expected"), [(400, 502), (401, 503), (429, 503), (500, 502)]
)
def test_api_errors_become_messages(use_client, api_status, expected):
    body = {"type": "error", "error": {"type": "api_error", "message": "private detail"}}
    transport = httpx2.MockTransport(lambda request: httpx2.Response(api_status, json=body))
    client = Anthropic(
        api_key="test", max_retries=0, http_client=httpx2.Client(transport=transport)
    )
    response = upload(use_client(client), PNG)
    assert response.status_code == expected
    assert "private detail" not in response.text


def test_missing_key(monkeypatch):
    monkeypatch.setattr(
        main.settings, "anthropic_api_key", main.settings.anthropic_api_key.__class__("")
    )
    assert upload(TestClient(app), PNG).status_code == 503

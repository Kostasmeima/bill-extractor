"""Ψεύτικα δεδομένα και πελάτης API για τα tests."""

import json

import httpx2
from anthropic import Anthropic

PNG = b"\x89PNG\r\n\x1a\n"
BILL = {
    "account_holder": "ΔΟΚΙΜΑΣΤΙΚΟΣ ΠΕΛΑΤΗΣ",
    "supply_address": {"street": "Εγνατία 25", "postal_code": "54630", "city": "Θεσσαλονίκη"},
    "mailing_address": None,
    "supply_number": "1 23456789-02 5",
}


def _message(text: str, model: str, stop_reason: str = "end_turn") -> httpx2.Response:
    return httpx2.Response(
        200,
        json={
            "id": "msg_test",
            "type": "message",
            "role": "assistant",
            "model": model,
            "content": [{"type": "text", "text": text}],
            "stop_reason": stop_reason,
            "stop_sequence": None,
            "usage": {"input_tokens": 1000, "output_tokens": 100},
        },
    )


def _client(reply) -> Anthropic:
    transport = httpx2.MockTransport(reply)
    return Anthropic(api_key="test", max_retries=0, http_client=httpx2.Client(transport=transport))


def fake_client(text: str, stop_reason: str = "end_turn") -> Anthropic:
    """Πελάτης που παίρνει έτοιμη απάντηση, χωρίς internet και χωρίς χρέωση."""
    return _client(lambda request: _message(text, "test-model", stop_reason))


def fake_models(answers: dict) -> tuple[Anthropic, list[str]]:
    """Άλλη απάντηση ανά μοντέλο: dict για λογαριασμό, str για σκέτο κείμενο, int για
    σφάλμα HTTP, list για άλλη απάντηση σε κάθε κλήση. Η δεύτερη τιμή γράφει ποια κλήθηκαν."""
    calls = []

    def reply(request: httpx2.Request) -> httpx2.Response:
        model = json.loads(request.content)["model"]
        calls.append(model)
        answer = answers[model]
        if isinstance(answer, list):
            answer = answer.pop(0)
        if isinstance(answer, int):
            error = {"type": "error", "error": {"type": "api_error", "message": "test"}}
            return httpx2.Response(answer, json=error)
        return _message(answer if isinstance(answer, str) else json.dumps(answer), model)

    return _client(reply), calls

import json

import pytest

from app.extractor import (
    ExtractionError,
    UnsupportedFileError,
    build_file_block,
    detect_media_type,
    extract_bill,
)
from tests.fakes import BILL, PNG, fake_client


@pytest.mark.parametrize(
    ("content", "expected"),
    [
        (b"%PDF-1.7", "application/pdf"),
        (b"\xff\xd8\xff\xe0", "image/jpeg"),
        (PNG, "image/png"),
    ],
)
def test_detects_supported_files(content, expected):
    assert detect_media_type(content) == expected


def test_rejects_other_files():
    with pytest.raises(UnsupportedFileError):
        detect_media_type(b"MZ this is an exe renamed to bill.pdf")


def test_pdf_is_sent_as_document_and_photo_as_image():
    assert build_file_block(b"%PDF-1.7")["type"] == "document"
    assert build_file_block(PNG)["type"] == "image"


def test_returns_data_and_usage():
    result = extract_bill(PNG, fake_client(json.dumps(BILL)), "test-model")
    assert result.data.supply_address.street == "Εγνατία 25"
    assert (result.input_tokens, result.output_tokens) == (1000, 100)


def test_refusal_is_an_error():
    client = fake_client(json.dumps(BILL), stop_reason="refusal")
    with pytest.raises(ExtractionError):
        extract_bill(PNG, client, "test-model")


def test_cut_off_answer_is_an_error():
    client = fake_client('{"account_hol', stop_reason="max_tokens")
    with pytest.raises(ExtractionError):
        extract_bill(PNG, client, "test-model")

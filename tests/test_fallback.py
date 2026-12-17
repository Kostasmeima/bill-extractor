import anthropic
import pytest

from app.extractor import ExtractionError, extract_with_fallback
from tests.fakes import BILL, PNG, fake_models

BAD = BILL | {"supply_number": "123"}
WORSE = BAD | {"account_holder": None}


def run(primary, fallback):
    client, calls = fake_models({"small": primary, "big": fallback})
    return extract_with_fallback(PNG, client, "small", "big"), calls


def test_two_equal_readings_do_not_call_the_second_model():
    result, calls = run(BILL, BILL)
    assert calls == ["small", "small"]
    assert (result.model, result.problems) == ("small", {})


def test_failed_check_calls_the_second_model():
    result, calls = run(BAD, BILL)
    assert calls == ["small", "small", "big"]
    assert (result.model, result.problems) == ("big", {})
    # Χρεώνονται όλες οι κλήσεις.
    assert (result.input_tokens, result.output_tokens) == (3000, 300)
    assert [call.model for call in result.calls] == ["small", "small", "big"]


def test_missing_value_beats_a_guess():
    result, _ = run(BAD, WORSE)
    assert result.model == "big"
    assert result.data.account_holder is None
    assert result.problems.keys() == {"supply_number", "account_holder"}


def test_different_readings_are_flagged():
    other_street = BILL["supply_address"] | {"street": "Εγνατία 52"}
    result, _ = run(BAD, BILL | {"supply_address": other_street})
    assert result.problems.keys() == {"supply_address.street"}


def test_spacing_and_case_are_not_a_difference():
    same_street = BILL["supply_address"] | {"street": "ΕΓΝΑΤΊΑ  25"}
    result, _ = run(BAD, BILL | {"supply_address": same_street})
    assert result.problems == {}


@pytest.mark.parametrize("failure", [500, "not json"])
def test_first_answer_survives_if_the_second_model_fails(failure):
    result, calls = run(BAD, failure)
    assert calls == ["small", "small", "big"]
    assert result.model == "small"
    assert result.problems.keys() == {"supply_number"}


TYPO = BILL | {"account_holder": "ΔΟΚΙΜΑΣΣΤΙΚΟΣ ΠΕΛΑΤΗΣ"}


def test_random_misreading_is_settled_by_the_second_model():
    result, calls = run([TYPO, BILL], BILL)
    assert sorted(calls) == ["big", "small", "small"]
    assert result.data.account_holder == BILL["account_holder"]
    assert result.problems == {}  # δύο στις τρεις αναγνώσεις συμφωνούν


def test_misreading_is_flagged_if_the_second_model_fails():
    result, _ = run([TYPO, BILL], 500)
    assert result.problems.keys() == {"account_holder"}


def test_one_unusable_reading_calls_the_second_model():
    result, _ = run(["not json", BILL], BILL)
    assert result.model == "big"
    assert result.problems == {}


def test_unusable_first_answer_calls_the_second_model():
    result, _ = run("not json", BILL)
    assert result.model == "big"


def test_error_when_both_answers_are_unusable():
    with pytest.raises(ExtractionError):
        run("not json", "not json")


def test_api_error_on_first_model_is_not_hidden():
    with pytest.raises(anthropic.APIError):
        run(500, BILL)

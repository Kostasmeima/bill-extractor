import pytest

from app.checks import find_problems
from app.schemas import BillExtraction
from tests.fakes import BILL


def bill(**changes) -> BillExtraction:
    return BillExtraction.model_validate(BILL | changes)


def address(postal_code):
    return {"street": "Εγνατία 25", "postal_code": postal_code, "city": "Θεσσαλονίκη"}


def test_good_bill_has_no_problems():
    assert find_problems(bill()) == {}


@pytest.mark.parametrize("printed", ["113 62", "113\u00a062", " 11362 "])
def test_spaces_are_removed_from_postal_code(printed):
    result = bill(supply_address=address(printed))
    assert result.supply_address.postal_code == "11362"
    assert find_problems(result) == {}


def test_bad_postal_codes():
    result = bill(supply_address=address("1136"), mailing_address=address("1136A"))
    assert find_problems(result).keys() == {
        "supply_address.postal_code",
        "mailing_address.postal_code",
    }


@pytest.mark.parametrize("number", ["1 23456789-02 5", "1-23456789-02", "123456789-02 5"])
def test_supply_number_formats(number):
    result = bill(supply_number=number)
    assert find_problems(result) == {}
    assert result.supply_number == number  # μένει όπως τυπώνεται


@pytest.mark.parametrize("number", ["05283614", "1234567890123", "RF1490773800", "1-2345678O-02"])
def test_bad_supply_numbers(number):
    assert find_problems(bill(supply_number=number)).keys() == {"supply_number"}


def test_missing_required_fields():
    result = bill(account_holder=None, supply_number="", supply_address=address(None))
    assert find_problems(result).keys() == {
        "account_holder",
        "supply_number",
        "supply_address.postal_code",
    }

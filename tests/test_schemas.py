import pytest
from pydantic import ValidationError

from app.schemas import BillExtraction

EMPTY_ADDRESS = {"street": None, "postal_code": None, "city": None}


def test_unreadable_field_can_be_null():
    bill = BillExtraction(
        account_holder="ΔΟΚΙΜΑΣΤΙΚΟΣ ΠΕΛΑΤΗΣ",
        supply_address=EMPTY_ADDRESS,
        mailing_address=None,
        supply_number=None,
    )
    assert bill.supply_number is None


def test_missing_field_is_rejected():
    with pytest.raises(ValidationError):
        BillExtraction(account_holder="ΔΟΚΙΜΑΣΤΙΚΟΣ ΠΕΛΑΤΗΣ")

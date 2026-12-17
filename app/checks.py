"""Έλεγχοι στα στοιχεία που έδωσε το μοντέλο."""

import re

from app.schemas import BillExtraction

MISSING = "Δεν βρέθηκε στο έγγραφο."


def find_problems(bill: BillExtraction) -> dict[str, str]:
    """Επιστρέφει {πεδίο: πρόβλημα}. Κενό σημαίνει ότι πέρασαν όλοι οι έλεγχοι."""
    problems = {}

    required = {
        "account_holder": bill.account_holder,
        "supply_number": bill.supply_number,
        "supply_address.street": bill.supply_address.street,
        "supply_address.postal_code": bill.supply_address.postal_code,
        "supply_address.city": bill.supply_address.city,
    }
    for field, value in required.items():
        if not value:
            problems[field] = MISSING

    postal_codes = {"supply_address.postal_code": bill.supply_address.postal_code}
    if bill.mailing_address:
        postal_codes["mailing_address.postal_code"] = bill.mailing_address.postal_code
    for field, value in postal_codes.items():
        if value and not re.fullmatch(r"[0-9]{5}", value):
            problems[field] = "Ο Τ.Κ. πρέπει να έχει 5 ψηφία."

    # 9 ψηφία, 2 ψηφία και προαιρετικό ψηφίο ελέγχου. Κάθε πάροχος βάζει αλλού κενά και παύλες.
    if bill.supply_number:
        digits = re.sub(r"[\s-]", "", bill.supply_number)
        if not re.fullmatch(r"[0-9]{11,12}", digits):
            problems["supply_number"] = "Ο αριθμός παροχής πρέπει να έχει 11 ή 12 ψηφία."

    return problems


def same(first: BillExtraction, second: BillExtraction) -> bool:
    """Ίδια στοιχεία, χωρίς να μετράνε κενά, στίξη και πεζά ή κεφαλαία."""
    first_fields, second_fields = flatten(first), flatten(second)
    return all(
        simplify(first_fields.get(field) or "") == simplify(second_fields.get(field) or "")
        for field in first_fields.keys() | second_fields.keys()
    )


def find_doubts(final: BillExtraction, readings: list[BillExtraction]) -> dict[str, str]:
    """Πεδία της τελικής απάντησης που δεν συμφωνούν με καμία από τις άλλες αναγνώσεις."""
    doubts = {}
    for field, value in flatten(final).items():
        others = [flatten(reading).get(field) for reading in readings]
        passed = [
            other
            for other, reading in zip(others, readings, strict=True)
            # Μια τιμή που έχει ήδη κοπεί στους ελέγχους δεν δημιουργεί αμφιβολία.
            if other and field not in find_problems(reading)
        ]
        if value and passed and simplify(value) not in [simplify(other) for other in passed]:
            doubts[field] = "Δεν διαβάστηκε με βεβαιότητα. Έλεγξέ το."
    return doubts


def flatten(bill: BillExtraction) -> dict[str, str | None]:
    """{'supply_address': {'city': 'Χ'}} γίνεται {'supply_address.city': 'Χ'}."""
    fields = {}
    for name, value in bill.model_dump().items():
        if isinstance(value, dict):
            fields |= {f"{name}.{key}": inner for key, inner in value.items()}
        else:
            fields[name] = value
    return fields


def simplify(value: str) -> str:
    """Αγνοεί κενά, στίξη και πεζά-κεφαλαία: 'ΑΓ.ΑΝΑΡΓΥΡΟΙ' ίδιο με 'Αγ. Αναργυροι'."""
    return "".join(char for char in value.casefold() if char.isalnum())

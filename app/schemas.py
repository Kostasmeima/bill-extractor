from pydantic import BaseModel, Field, field_validator


class Address(BaseModel):
    street: str | None = Field(description="Οδός και αριθμός, π.χ. 'Εγνατία 25'.")
    postal_code: str | None = Field(description="Ταχυδρομικός κώδικας, 5 ψηφία.")
    city: str | None = Field(description="Πόλη ή περιοχή.")

    @field_validator("postal_code")
    @classmethod
    def remove_spaces(cls, value: str | None) -> str | None:
        """Κάποιοι λογαριασμοί τυπώνουν τον Τ.Κ. με κενό, π.χ. '113 62'."""
        return "".join(value.split()) if value else value


class BillExtraction(BaseModel):
    account_holder: str | None = Field(
        description="Ονοματεπώνυμο του δικαιούχου του λογαριασμού, όπως τυπώνεται."
    )
    supply_address: Address = Field(
        description="Διεύθυνση του ακινήτου που ηλεκτροδοτείται. "
        "Όχι η ταχυδρομική διεύθυνση και όχι η διεύθυνση του παρόχου."
    )
    mailing_address: Address | None = Field(
        description="Διεύθυνση αποστολής του λογαριασμού, αν τυπώνεται ξεχωριστά."
    )
    supply_number: str | None = Field(
        description="Αριθμός παροχής, ακριβώς όπως τυπώνεται. Όχι κωδικός πελάτη, "
        "λογαριασμός συμβολαίου, αριθμός μετρητή ή κωδικός πληρωμής."
    )

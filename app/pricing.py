"""Υπολογίζει το κόστος μιας κλήσης από τον δημόσιο τιμοκατάλογο."""

from dataclasses import dataclass

# https://platform.claude.com/docs/en/about-claude/pricing (17/12/2026)
# Δολάρια ανά 1.000.000 tokens: (είσοδος, έξοδος). Ισχύει για είσοδο έως 100.000 tokens.
PRICES_USD = {
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-sonnet-5-5": (2.00, 10.00),
}
# Ισοτιμία αναφοράς της ΕΚΤ, 16/12/2026
USD_PER_EUR = 1.0704


@dataclass
class Cost:
    eur: float
    calculation: str


def call_cost(model: str, input_tokens: int, output_tokens: int) -> Cost:
    input_price, output_price = PRICES_USD[model]
    usd = (input_tokens * input_price + output_tokens * output_price) / 1_000_000
    eur = usd / USD_PER_EUR
    return Cost(
        eur=round(eur, 6),
        calculation=(
            f"({input_tokens} × {input_price:.2f}$ + {output_tokens} × {output_price:.2f}$)"
            f" / 1.000.000 = {usd:.6f}$, και {usd:.6f}$ / {USD_PER_EUR} = {eur:.6f}€"
        ),
    )

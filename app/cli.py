"""Δοκιμή από το τερματικό: uv run python -m app.cli samples/αρχείο.pdf"""

import sys
from pathlib import Path

from anthropic import Anthropic

from app.config import settings
from app.extractor import extract_with_fallback


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("Χρήση: uv run python -m app.cli samples/αρχείο.pdf")

    path = Path(sys.argv[1])
    if not path.is_file():
        sys.exit(f"Δεν βρέθηκε το αρχείο: {path}")

    api_key = settings.anthropic_api_key.get_secret_value()
    if not api_key:
        sys.exit("Λείπει το ANTHROPIC_API_KEY από το αρχείο .env")

    client = Anthropic(api_key=api_key, timeout=60, max_retries=2)
    result = extract_with_fallback(
        path.read_bytes(), client, settings.primary_model, settings.fallback_model
    )

    print(result.data.model_dump_json(indent=2))
    for field, problem in result.problems.items():
        print(f"Έλεγξε το {field}: {problem}")
    print(f"\nΜοντέλο: {result.model}")
    print(f"Χρόνος: {result.seconds} δευτ.")
    print(f"Tokens: {result.input_tokens} είσοδος, {result.output_tokens} έξοδος")


if __name__ == "__main__":
    main()

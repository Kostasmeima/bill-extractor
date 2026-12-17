"""Τρέχει τους λογαριασμούς και γράφει ένα JSON για τον καθένα στον φάκελο results.

uv run python -m scripts.run_samples samples/*.pdf
"""

import glob
import json
import sys
from pathlib import Path

from app.config import settings
from app.extractor import extract_with_fallback
from app.main import get_client
from app.pricing import call_cost

OUTPUT = Path("results")


def main() -> None:
    # Στα Windows το τερματικό δεν αναπτύσσει μόνο του το *.pdf
    paths = [Path(name) for pattern in sys.argv[1:] for name in sorted(glob.glob(pattern))]
    if not paths:
        sys.exit("Χρήση: uv run python -m scripts.run_samples samples/*.pdf")

    client = get_client()
    OUTPUT.mkdir(exist_ok=True)
    for path in paths:
        result = extract_with_fallback(
            path.read_bytes(), client, settings.primary_model, settings.fallback_model
        )
        costs = [
            call_cost(call.model, call.input_tokens, call.output_tokens) for call in result.calls
        ]
        report = {
            "αρχείο": path.name,
            "στοιχεία": result.data.model_dump(),
            "πεδία_για_έλεγχο": result.problems,
            "μοντέλο": result.model,
            "χρόνος_απόκρισης_δευτ": result.seconds,
            "tokens_εισόδου": result.input_tokens,
            "tokens_εξόδου": result.output_tokens,
            "κόστος_ευρώ": round(sum(cost.eur for cost in costs), 6),
            "υπολογισμός": [cost.calculation for cost in costs],
        }
        target = OUTPUT / f"{path.stem}.json"
        target.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"{target}: {result.seconds} δευτ., {report['κόστος_ευρώ']:.6f}€")


if __name__ == "__main__":
    main()

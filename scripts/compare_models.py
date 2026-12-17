"""Συγκρίνει τα δύο μοντέλα στα ίδια αρχεία, πεδίο προς πεδίο.

Το samples/expected.json έχει τις σωστές απαντήσεις, γραμμένες με το χέρι.
uv run python -m scripts.compare_models 3
"""

import json
import statistics
import sys
from pathlib import Path

from app.checks import flatten, simplify
from app.config import settings
from app.extractor import extract_bill, extract_with_fallback
from app.main import get_client
from app.pricing import call_cost
from app.schemas import BillExtraction

SAMPLES = Path("samples")


def wrong_fields(expected: BillExtraction, actual: BillExtraction) -> list[str]:
    want, got = flatten(expected), flatten(actual)
    return [
        field
        for field in want.keys() | got.keys()
        if simplify(want.get(field) or "") != simplify(got.get(field) or "")
    ]


def main() -> None:
    rounds = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    expected = {
        Path(name).stem: BillExtraction.model_validate(bill)
        for name, bill in json.loads(
            (SAMPLES / "expected.json").read_text(encoding="utf-8")
        ).items()
    }
    # Τα PDF τρέχουν πολλές φορές, οι φωτογραφίες μία.
    files = [(SAMPLES / f"{stem}.pdf", stem) for stem in expected for _ in range(rounds)]
    for stem in expected:
        files += [(path, stem) for path in sorted(SAMPLES.glob(f"photos/{stem}_[td]*.jpg"))]

    client = get_client()
    primary, fallback = settings.primary_model, settings.fallback_model
    for model in (primary, fallback, "εφαρμογή"):
        escalated = 0
        times, costs, inputs, outputs, errors, total = [], [], [], [], [], 0
        for path, stem in files:
            if model == "εφαρμογή":
                result = extract_with_fallback(path.read_bytes(), client, primary, fallback)
                escalated += len(result.calls) > 2
            else:
                result = extract_bill(path.read_bytes(), client, model)
            times.append(result.seconds)
            inputs.append(result.input_tokens)
            outputs.append(result.output_tokens)
            costs.append(
                sum(call_cost(c.model, c.input_tokens, c.output_tokens).eur for c in result.calls)
            )
            total += 8
            errors += [f"{path.name}: {f}" for f in wrong_fields(expected[stem], result.data)]
            if result.problems:
                print(f"  {model} {path.name}: {result.problems}")
        print(
            f"{model}: {len(files)} κλήσεις, {total - len(errors)}/{total} πεδία σωστά, "
            f"διάμεσος {statistics.median(times):.2f} δευτ., μέγιστος {max(times):.2f}, "
            f"μέσος όρος tokens {statistics.mean(inputs):.0f} είσοδος {statistics.mean(outputs):.0f} "
            f"έξοδος, {statistics.mean(costs):.6f}€ ανά λογαριασμό"
        )
        if model == "εφαρμογή":
            print(f"   κλήθηκε το ισχυρό μοντέλο σε {escalated} από {len(files)}")
        for error in errors:
            print("   λάθος:", error)


if __name__ == "__main__":
    main()

import pytest

from app.pricing import USD_PER_EUR, call_cost


def test_cost_per_million_tokens():
    assert call_cost("claude-haiku-5-5", 1_000_000, 0).eur == pytest.approx(
        0.10 / USD_PER_EUR, abs=1e-6
    )
    assert call_cost("claude-sonnet-5-5", 0, 1_000_000).eur == pytest.approx(
        10 / USD_PER_EUR, abs=1e-6
    )

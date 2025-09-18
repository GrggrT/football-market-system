
from __future__ import annotations


def clv_pct(odds_placed: float, odds_close: float) -> float:
    """Return the percentage change in fair value between placement and close."""

    if odds_placed <= 0:
        return 0.0
    return round((odds_close / odds_placed - 1.0) * 100.0, 4)


def clv_prob_delta(prob_model: float, prob_close: float) -> float:
    """Return the change in probability in absolute percentage points."""

    return round((prob_close - prob_model) * 100.0, 4)


from __future__ import annotations

from typing import Dict


def remove_vig_1x2(odds: Dict[str, float]) -> Dict[str, float]:
    """Return implied probabilities normalised to exactly 1.0 for 1X2 markets."""

    implied = {key: (1.0 / value) if value else 0.0 for key, value in odds.items()}
    total = sum(implied.values())
    if total == 0:
        return {key: 0.0 for key in odds}
    base = {k: implied[k] / total for k in odds}
    keys = list(odds.keys())
    result: Dict[str, float] = {}
    running = 0.0
    # Round all but the last key
    for key in keys[:-1]:
        val = round(base.get(key, 0.0), 4)
        result[key] = val
        running += val
    # Assign remainder to the last key to enforce sum=1.0
    last_key = keys[-1]
    result[last_key] = round(max(0.0, 1.0 - running), 4)
    return result


def remove_vig_pair(over_odds: float, under_odds: float) -> Dict[str, float]:
    """Return no-vig probabilities for paired markets (totals/AH)."""

    p_over = 1.0 / over_odds if over_odds else 0.0
    p_under = 1.0 / under_odds if under_odds else 0.0
    total = p_over + p_under
    if total == 0:
        return {"over": 0.5, "under": 0.5}
    return {"over": round(p_over / total, 4), "under": round(p_under / total, 4)}

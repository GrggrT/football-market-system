
from __future__ import annotations

from typing import Dict

import numpy as np

from .dixon_coles import DixonColesModel


def build_score_matrix(model: DixonColesModel, max_goals: int = 5) -> np.ndarray:
    """Return the score matrix for the provided model."""

    return model.score_matrix(max_goals=max_goals)


def _prob_over(matrix: np.ndarray, line: float) -> float:
    total_prob = 0.0
    for i, row in enumerate(matrix):
        for j, prob in enumerate(row):
            if i + j > line:
                total_prob += float(prob)
    return total_prob


def _prob_ah(matrix: np.ndarray, handicap: float) -> float:
    total = 0.0
    push_line = handicap + 0.0
    for i, row in enumerate(matrix):
        for j, prob in enumerate(row):
            diff = i - j - push_line
            if diff > 0:
                total += float(prob)
    return total


def price_markets(matrix: np.ndarray) -> Dict[str, Dict[str, float]]:
    """Derive market probabilities and fair odds from a score matrix."""

    home_win = float(np.tril(matrix, k=-1).sum())
    away_win = float(np.triu(matrix, k=1).sum())
    draw = float(np.trace(matrix))

    totals_over = _prob_over(matrix, 2.5)
    # normalise paired markets to sum to 1 after rounding
    totals_over_r = round(totals_over, 4)
    totals_under_r = round(max(0.0, 1.0 - totals_over_r), 4)

    ah_home = _prob_ah(matrix, -0.25)
    ah_home_r = round(ah_home, 4)
    ah_away_r = round(max(0.0, 1.0 - ah_home_r), 4)

    def fair_odds(prob: float) -> float:
        return float('inf') if prob == 0 else round(1.0 / prob, 4)

    # enforce 1x2 normalisation to 1.0 after rounding
    H = round(home_win, 4)
    D = round(draw, 4)
    A = round(max(0.0, 1.0 - H - D), 4)

    markets = {
        '1x2': {
            'H': H,
            'D': D,
            'A': A,
            'H_odds': fair_odds(H),
            'D_odds': fair_odds(D),
            'A_odds': fair_odds(A),
        },
        'totals': {
            'O2.5': totals_over_r,
            'U2.5': totals_under_r,
            'O2.5_odds': fair_odds(totals_over_r),
            'U2.5_odds': fair_odds(totals_under_r),
        },
        'ah': {
            'AH-0.25': ah_home_r,
            'AH+0.25': ah_away_r,
            'AH-0.25_odds': fair_odds(ah_home_r),
            'AH+0.25_odds': fair_odds(ah_away_r),
        },
    }
    return markets

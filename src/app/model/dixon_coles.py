
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np
from scipy.stats import poisson


@dataclass
class DixonColesModel:
    """Minimal Dixon-Coles style Poisson model."""

    league: str
    lambda_home: float
    lambda_away: float
    rho: float = 0.0

    def score_matrix(self, max_goals: int = 5) -> np.ndarray:
        """Return a score probability matrix using independent Poisson processes."""
        home_goals = np.arange(0, max_goals + 1)
        away_goals = np.arange(0, max_goals + 1)
        # Use scipy.stats.poisson PMF to avoid deprecated/removed numpy.factorial
        home_probs = poisson.pmf(home_goals, self.lambda_home)
        away_probs = poisson.pmf(away_goals, self.lambda_away)
        matrix = np.outer(home_probs, away_probs)
        matrix /= matrix.sum()
        return matrix


def train_dixon_coles(fixtures: Iterable[dict], league: str) -> DixonColesModel:
    """Estimate average attack/defence rates for a league."""

    goals_home = []
    goals_away = []
    for fixture in fixtures:
        goals_home.append(float(fixture.get('home_goals', 1.4)))
        goals_away.append(float(fixture.get('away_goals', 1.1)))
    lambda_home = float(np.mean(goals_home)) if goals_home else 1.4
    lambda_away = float(np.mean(goals_away)) if goals_away else 1.1
    return DixonColesModel(league=league, lambda_home=lambda_home, lambda_away=lambda_away)

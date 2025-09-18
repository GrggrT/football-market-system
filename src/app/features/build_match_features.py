
from __future__ import annotations

import pandas as pd


def build_match_features(team_features: pd.DataFrame) -> pd.DataFrame:
    """Aggregate team features to match-level markers."""

    if team_features.empty:
        return team_features
    grouped = team_features.groupby("team", as_index=False).agg(
        {
            "form": "mean",
            "goals_for": "mean",
            "goals_against": "mean",
            "xg_proxy": "mean",
            "congestion_index": "mean",
        }
    )
    grouped["attack_strength"] = grouped["goals_for"] - 0.5 * grouped["goals_against"]
    grouped["defence_strength"] = grouped["goals_against"]
    return grouped

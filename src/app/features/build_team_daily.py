
from __future__ import annotations

from datetime import datetime
from typing import Iterable

import pandas as pd


def build_team_daily_features(fixtures: Iterable[dict]) -> pd.DataFrame:
    """Compute rolling form proxies for each team/day."""

    records = []
    for fixture in fixtures:
        team = fixture.get("team") or fixture.get("team_name", "unknown")
        goals_for = float(fixture.get("goals_for", 0))
        goals_against = float(fixture.get("goals_against", 0))
        ts = int(fixture.get("ts", datetime.utcnow().timestamp()))
        rest_days = float(fixture.get("rest_days", 3))
        records.append(
            {
                "team": team,
                "ts": ts,
                "form": goals_for - goals_against,
                "goals_for": goals_for,
                "goals_against": goals_against,
                "rest_days": rest_days,
                "congestion_index": max(0.0, 5.0 - rest_days),
                "xg_proxy": fixture.get("xg", goals_for * 1.1),
            }
        )
    return pd.DataFrame.from_records(records)

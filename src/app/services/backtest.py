
from __future__ import annotations

from datetime import datetime
from typing import Dict


def run_backtest(league: str, start_date: str, end_date: str) -> Dict[str, float]:
    """Return deterministic stub metrics for a backtest window."""

    days = (datetime.fromisoformat(end_date) - datetime.fromisoformat(start_date)).days + 1
    return {
        'league': league,
        'start': start_date,
        'end': end_date,
        'days': days,
        'logloss': 0.3,
        'brier': 0.18,
    }

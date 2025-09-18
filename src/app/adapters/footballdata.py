
from __future__ import annotations

from pathlib import Path
from typing import Optional

import pandas as pd


class FootballDataLoader:
    """Load historical closing odds CSVs for calibration workflows."""

    def __init__(self, base_path: Optional[Path] = None) -> None:
        self.base_path = base_path or Path('tests/golden_data')

    def load_closing_odds(self, filename: str) -> pd.DataFrame:
        """Return a DataFrame of historical odds data."""
        path = filename if Path(filename).is_file() else self.base_path / filename
        if not path.exists():
            return pd.DataFrame(columns=['fixture_id', 'market', 'selection', 'odds'])
        return pd.read_csv(path)

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from app.db.repo import DatabaseRepo
from app.settings import AppSettings


def test_epoch_utc_and_iso_dates(tmp_path: Path) -> None:
    settings = AppSettings(database_url=f"sqlite:///{tmp_path/'utc.db'}")
    repo = DatabaseRepo(settings.database_url)
    repo.apply_migrations(Path('db/migrations'))

    now_ts = int(datetime.now(timezone.utc).timestamp())
    today = datetime.now(timezone.utc).date().isoformat()

    bet = {
        'fixture_id': 999,
        'league': 'EPL',
        'season': '2024',
        'market': '1x2',
        'selection': 'H',
        'placed_ts': now_ts,
        'odds_placed': 2.0,
        'prob_model': 0.5,
        'stake': 10.0,
        'kelly_frac': 0.5,
        'exec_status': 'placed',
        'result': None,
        'settled_ts': None,
        'odds_close': None,
        'clv_pct': None,
        'clv_prob_delta': None,
        'notes': '',
    }
    repo.log_bet(bet)

    rows = repo.list_bets(today)
    assert any(r['fixture_id'] == 999 for r in rows)

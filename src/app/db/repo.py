from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

from ..settings import get_settings


class DatabaseRepo:
    """SQLite repository providing helper methods for CLI/API flows."""

    def __init__(self, database_url: Optional[str] = None) -> None:
        settings = get_settings()
        self.database_url = database_url or settings.database_url
        if self.database_url.startswith('sqlite:///'):
            self.sqlite_path = Path(self.database_url.replace('sqlite:///', '', 1))
        else:
            self.sqlite_path = settings.sqlite_path
        Path(self.sqlite_path).parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.sqlite_path)
        try:
            conn.row_factory = sqlite3.Row
            yield conn
            conn.commit()
        finally:
            conn.close()

    def apply_migrations(self, migrations_dir: Path = Path('db/migrations')) -> None:
        if not migrations_dir.is_absolute():
            base = Path(__file__).resolve().parents[3]
            migrations_dir = (base / migrations_dir).resolve()
        sql_files = sorted(migrations_dir.glob('*.sql'))
        with self._connection() as conn:
            for path in sql_files:
                conn.executescript(path.read_text(encoding='utf-8'))

    def upsert_odds_snapshot(self, snapshot: Dict[str, Any]) -> None:
        with self._connection() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO odds_snapshots
                (fixture_id, book, market, selection, ts, odds, price_source, snapshot_type)
                VALUES (:fixture_id, :book, :market, :selection, :ts, :odds, :price_source, :snapshot_type)
                """,
                snapshot,
            )

    def log_bet(self, bet: Dict[str, Any]) -> int:
        with self._connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO bets
                (fixture_id, league, season, market, selection, placed_ts, odds_placed, prob_model, stake, kelly_frac, exec_status, result, settled_ts, odds_close, clv_pct, clv_prob_delta, notes)
                VALUES (:fixture_id, :league, :season, :market, :selection, :placed_ts, :odds_placed, :prob_model, :stake, :kelly_frac, :exec_status, :result, :settled_ts, :odds_close, :clv_pct, :clv_prob_delta, :notes)
                """,
                bet,
            )
            return int(cur.lastrowid)

    def append_clv_log(self, log: Dict[str, Any]) -> None:
        with self._connection() as conn:
            conn.execute(
                'INSERT INTO clv_logs (bet_id, ts, odds_live) VALUES (:bet_id, :ts, :odds_live)',
                log,
            )

    def upsert_daily_metric(self, metric: Dict[str, Any]) -> None:
        with self._connection() as conn:
            conn.execute(
                """
                INSERT INTO metrics_daily (d, n_bets, roi, clv_mean, clv_pos_share, logloss, brier)
                VALUES (:d, :n_bets, :roi, :clv_mean, :clv_pos_share, :logloss, :brier)
                ON CONFLICT(d) DO UPDATE SET
                    n_bets = excluded.n_bets,
                    roi = excluded.roi,
                    clv_mean = excluded.clv_mean,
                    clv_pos_share = excluded.clv_pos_share,
                    logloss = excluded.logloss,
                    brier = excluded.brier
                """,
                metric,
            )

    def list_bets(self, date_str: str) -> List[Dict[str, Any]]:
        query = "SELECT * FROM bets WHERE date(placed_ts, 'unixepoch') = ?"
        with self._connection() as conn:
            rows = conn.execute(query, (date_str,)).fetchall()
        return [dict(row) for row in rows]

    def list_metrics(self, date_str: str) -> List[Dict[str, Any]]:
        with self._connection() as conn:
            rows = conn.execute('SELECT * FROM metrics_daily WHERE d = ?', (date_str,)).fetchall()
        return [dict(row) for row in rows]


def main() -> None:
    repo = DatabaseRepo()
    repo.apply_migrations()


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Apply database migrations')
    parser.add_argument('--apply', action='store_true', help='Apply migrations')
    args = parser.parse_args()
    if args.apply:
        main()
    else:
        main()

from __future__ import annotations

import csv
import json
import subprocess
import time
from pathlib import Path
from typing import Dict

from ..adapters.budget import BudgetManager
from ..db.repo import DatabaseRepo


def _ensure_reports_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def _git_revision() -> str:
    try:
        result = subprocess.run(
            ['git', 'rev-parse', 'HEAD'],
            check=True,
            capture_output=True,
            text=True,
        )
        return result.stdout.strip()
    except Exception:  # pragma: no cover - fallback when git unavailable
        return 'unknown'


def generate_daily_report(
    date_str: str,
    repo: DatabaseRepo,
    budget: BudgetManager,
    reports_dir: Path | str = Path('reports'),
) -> Dict[str, object]:
    """Write JSON + CSV summaries for the target date."""

    reports_path = Path(reports_dir)
    _ensure_reports_dir(reports_path)

    bets = repo.list_bets(date_str)
    metrics = repo.list_metrics(date_str)

    total_stake = sum(float(bet.get('stake', 0.0)) for bet in bets)
    clv_values = [float(bet.get('clv_pct', 0.0)) for bet in bets if bet.get('clv_pct') is not None]
    clv_mean = sum(clv_values) / len(clv_values) if clv_values else 0.0
    clv_pos_share = sum(1 for value in clv_values if value > 0) / len(clv_values) if clv_values else 0.0

    if metrics:
        metric_row = metrics[0]
    else:
        metric_row = {
            'd': date_str,
            'n_bets': len(bets),
            'roi': sum(clv_values) / 100.0 if clv_values else 0.0,
            'clv_mean': clv_mean,
            'clv_pos_share': clv_pos_share,
            'logloss': 0.0,
            'brier': 0.0,
        }

    roi_pct = float(metric_row.get('roi', 0.0)) * 100.0

    snapshot = budget.snapshot()
    report = {
        'date': date_str,
        'bets': bets,
        'metrics': metric_row,
        'clv_summary': {
            'mean_pct': round(float(metric_row.get('clv_mean', clv_mean)), 4),
            'positive_share': round(float(metric_row.get('clv_pos_share', clv_pos_share)), 4),
            'roi_pct': round(roi_pct, 4),
        },
        'loss_metrics': {
            'logloss': float(metric_row.get('logloss', 0.0)),
            'brier': float(metric_row.get('brier', 0.0)),
        },
        'api_budget': {
            'day': snapshot.day,
            'spent': snapshot.spent,
            'skipped': snapshot.skipped,
            'remaining': budget.remaining(),
        },
        'version_info': {
            'git_sha': _git_revision(),
            'build_ts': int(time.time()),
        },
    }

    json_path = reports_path / f'daily_{date_str}.json'
    json_path.write_text(json.dumps(report, indent=2), encoding='utf-8')

    csv_path = reports_path / f'daily_{date_str}.csv'
    with csv_path.open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(metric_row.keys()))
        writer.writeheader()
        writer.writerow(metric_row)

    return report

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from app.adapters.budget import BudgetManager
from app.db.repo import DatabaseRepo
from app.logging_utils import setup_logging
from app.services.clv import clv_pct, clv_prob_delta
from app.services.reports import generate_daily_report
from app.settings import AppSettings


def test_clv_functions() -> None:
    assert clv_pct(2.0, 2.2) > 0
    assert clv_prob_delta(0.4, 0.5) == 10.0


def test_generate_daily_report(tmp_path: Path, monkeypatch) -> None:
    setup_logging()
    settings = AppSettings(database_url=f"sqlite:///{tmp_path/'test.db'}")
    repo = DatabaseRepo(settings.database_url)
    repo.apply_migrations(Path('db/migrations'))
    date_str = datetime.now(timezone.utc).date().isoformat()
    budget = BudgetManager(storage_path=tmp_path / 'budget.json', daily_limit=settings.daily_api_limit)
    monkeypatch.setattr('app.services.reports._git_revision', lambda: 'test-sha')
    report = generate_daily_report(date_str, repo, budget, reports_dir=tmp_path)
    assert report['date'] == date_str

    budget_block = report['api_budget']
    assert isinstance(budget_block['spent'], int)
    assert isinstance(budget_block['remaining'], int)
    assert isinstance(budget_block['skipped'], int)
    assert isinstance(budget_block['day'], str)

    clv_summary = report['clv_summary']
    assert 'mean_pct' in clv_summary
    assert 'positive_share' in clv_summary
    assert 'roi_pct' in clv_summary

    loss_metrics = report['loss_metrics']
    assert set(loss_metrics.keys()) == {'logloss', 'brier'}

    version_info = report['version_info']
    assert version_info['git_sha'] == 'test-sha'
    assert isinstance(version_info['build_ts'], int)

    assert (tmp_path / f'daily_{date_str}.json').exists()
    assert (tmp_path / f'daily_{date_str}.csv').exists()

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from app.adapters.budget import BudgetManager
from app.db.repo import DatabaseRepo
from app.services.reports import generate_daily_report
from app.settings import AppSettings


def test_report_includes_api_budget(tmp_path: Path) -> None:
    settings = AppSettings(database_url=f"sqlite:///{tmp_path/'models.db'}")
    repo = DatabaseRepo(settings.database_url)
    repo.apply_migrations(Path('db/migrations'))

    budget = BudgetManager(storage_path=tmp_path / 'budget.json', daily_limit=3)
    # Spend one call to mutate snapshot
    budget.spend(1)

    today = datetime.now(timezone.utc).date().isoformat()
    report = generate_daily_report(today, repo, budget, reports_dir=tmp_path)

    path = tmp_path / f'daily_{today}.json'
    data = json.loads(path.read_text(encoding='utf-8'))
    assert 'api_budget' in data
    assert data['api_budget']['day'] == budget.snapshot().day
    assert data['api_budget']['spent'] >= 1

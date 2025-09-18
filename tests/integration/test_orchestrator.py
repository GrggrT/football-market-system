from __future__ import annotations

from datetime import datetime
from pathlib import Path

from app.adapters.budget import BudgetManager
from app.db.repo import DatabaseRepo
from app.logging_utils import setup_logging
from app.services.orchestrator import Orchestrator
from app.settings import AppSettings

REPO_ROOT = Path(__file__).resolve().parents[2]
MIGRATIONS_DIR = REPO_ROOT / 'db' / 'migrations'


def _make_orchestrator(tmp_path: Path, daily_limit: int = 100):
    db_path = tmp_path / 'models.db'
    settings = AppSettings(database_url=f'sqlite:///{db_path}', daily_api_limit=daily_limit, cache_dir=str(tmp_path / 'cache'))
    repo = DatabaseRepo(settings.database_url)
    repo.apply_migrations(MIGRATIONS_DIR)
    budget = BudgetManager(storage_path=tmp_path / 'budget.json', daily_limit=daily_limit)
    return Orchestrator(settings=settings, repo=repo, budget=budget), budget


def test_orchestrate_modes(tmp_path: Path) -> None:
    orchestrator, budget = _make_orchestrator(tmp_path)
    today = datetime.utcnow().date().isoformat()
    for mode in ['overnight', 't75', 'nightly']:
        result = orchestrator.run(mode, target_date=today)
        assert result.mode == mode
        assert result.monitor_set_size >= 0
    assert budget.remaining() == orchestrator.budget.remaining()


def test_integration_over_budget(tmp_path: Path) -> None:
    orchestrator, budget = _make_orchestrator(tmp_path, daily_limit=3)
    today = datetime.utcnow().date().isoformat()
    result = orchestrator.run('overnight', target_date=today)
    assert result.degraded is True
    assert 'budget_degrade' in result.events
    assert 'orchestrate_degrade' in result.events
    assert budget.remaining() >= 0


def test_monitor_cap_formula(tmp_path: Path) -> None:
    orchestrator, budget = _make_orchestrator(tmp_path, daily_limit=50)
    today = datetime.utcnow().date().isoformat()
    result = orchestrator.run('overnight', target_date=today)
    expected = max(0, (budget.remaining() - 15) // 2)
    assert result.monitor_set_size == expected
    assert result.degraded is False


def test_orchestrator_budget_logs(tmp_path: Path, caplog) -> None:
    setup_logging()
    caplog.clear()
    caplog.set_level('INFO', logger='budget')
    orchestrator, budget = _make_orchestrator(tmp_path, daily_limit=3)
    today = datetime.utcnow().date().isoformat()
    result = orchestrator.run('overnight', target_date=today)
    assert result.degraded is True
    budget_events = [getattr(record, 'event', None) for record in caplog.records]
    assert 'budget_degrade' in budget_events

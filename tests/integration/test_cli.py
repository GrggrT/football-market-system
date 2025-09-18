from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from app.cli.main import app
from app.settings import get_settings

runner = CliRunner()


def test_cli_orchestrate(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv('DATABASE_URL', f'sqlite:///{tmp_path / "cli.db"}')
    monkeypatch.setenv('CACHE_DIR', str(tmp_path / 'cache'))
    get_settings.cache_clear()
    result = runner.invoke(app, ['orchestrate', '--mode', 'overnight', '--date', '2024-01-01'])
    assert result.exit_code == 0
    payload = json.loads(result.stdout.strip())
    assert payload['mode'] == 'overnight'
    get_settings.cache_clear()


def test_cli_daily_report(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv('DATABASE_URL', f'sqlite:///{tmp_path / "cli-report.db"}')
    monkeypatch.setenv('CACHE_DIR', str(tmp_path / 'cache'))
    get_settings.cache_clear()
    result = runner.invoke(app, ['daily-report', '--date', '2024-01-01'])
    assert result.exit_code == 0
    payload = json.loads(result.stdout.strip())
    assert payload['date'] == '2024-01-01'
    get_settings.cache_clear()

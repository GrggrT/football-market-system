from __future__ import annotations

import os
from pathlib import Path
from typing import Generator

import pytest

from app.settings import get_settings


@pytest.fixture(autouse=True)
def _reset_settings(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Generator[None, None, None]:
    monkeypatch.setenv('DATABASE_URL', f'sqlite:///{tmp_path / "test.db"}')
    monkeypatch.setenv('CACHE_DIR', str(tmp_path / 'cache'))
    monkeypatch.setenv('DAILY_API_LIMIT', '100')
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture(autouse=True)
def _stable_random(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('PYTHONHASHSEED', '0')
    try:
        import numpy as np  # type: ignore
    except Exception:  # pragma: no cover - numpy optional
        return None
    np.random.seed(1337)

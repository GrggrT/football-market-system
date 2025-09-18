from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from ..settings import get_settings


@dataclass
class BudgetSnapshot:
    """Snapshot of API usage for a single UTC day."""

    day: str
    spent: int
    skipped: int


class BudgetManager:
    """Persist and enforce the API budget."""

    def __init__(self, storage_path: Path | str | None = None, daily_limit: int | None = None) -> None:
        settings = get_settings()
        if storage_path is None:
            storage_path = Path(settings.cache_dir) / 'budget.json'
        if daily_limit is None:
            daily_limit = settings.daily_api_limit
        self.storage_path = Path(storage_path)
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self.daily_limit = daily_limit
        self._state = self._load()

    @staticmethod
    def _today() -> str:
        return datetime.now(timezone.utc).date().isoformat()

    def _load(self) -> BudgetSnapshot:
        if self.storage_path.exists():
            try:
                data = json.loads(self.storage_path.read_text(encoding='utf-8'))
                return BudgetSnapshot(
                    day=data.get('day', self._today()),
                    spent=int(data.get('spent', 0)),
                    skipped=int(data.get('skipped', 0)),
                )
            except json.JSONDecodeError:
                pass
        snapshot = BudgetSnapshot(day=self._today(), spent=0, skipped=0)
        self._store(snapshot)
        return snapshot

    def _store(self, snapshot: BudgetSnapshot) -> None:
        self.storage_path.write_text(json.dumps(snapshot.__dict__), encoding='utf-8')

    def reset_if_new_day(self) -> None:
        today = self._today()
        if self._state.day != today:
            self._state = BudgetSnapshot(day=today, spent=0, skipped=0)
            self._store(self._state)

    def can_spend(self, n: int = 1) -> bool:
        self.reset_if_new_day()
        return self._state.spent + n <= self.daily_limit

    def spend(self, n: int = 1) -> None:
        self.reset_if_new_day()
        self._state.spent = min(self.daily_limit, self._state.spent + n)
        self._store(self._state)

    def mark_skip(self, n: int = 1) -> None:
        self.reset_if_new_day()
        self._state.skipped += n
        self._store(self._state)

    def remaining(self) -> int:
        self.reset_if_new_day()
        return max(0, self.daily_limit - self._state.spent)

    def snapshot(self) -> BudgetSnapshot:
        self.reset_if_new_day()
        return self._state


from __future__ import annotations

from typing import Iterable

from ..db.repo import DatabaseRepo


def persist_snapshot(repo: DatabaseRepo, snapshots: Iterable[dict]) -> None:
    """Persist odds snapshots in an idempotent fashion."""

    for snapshot in snapshots:
        repo.upsert_odds_snapshot(snapshot)

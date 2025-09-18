
from __future__ import annotations

from typing import Iterable, List, Tuple


def ingest_lineups(lineups: Iterable[dict]) -> List[Tuple[str, float]]:
    """Transform lineup payloads into positional impact scores."""

    mapping = {"G": 0.1, "D": 0.05, "M": 0.0, "F": 0.2}
    impacts: List[Tuple[str, float]] = []
    for lineup in lineups:
        player = lineup.get("player", "unknown")
        position = lineup.get("position", "M")
        base = mapping.get(position, 0.0)
        rating = float(lineup.get("rating", 6.5))
        impacts.append((player, base + rating / 100.0))
    return impacts

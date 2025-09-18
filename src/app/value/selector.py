
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List, Mapping, Optional


@dataclass
class Selection:
    fixture_id: int
    league: str
    market: str
    selection: str
    edge: float
    deadline_ts: int


def select_value_bets(
    priced_markets: Iterable[Mapping[str, float]],
    risk_profile: Mapping[str, object],
    *,
    max_bets: Optional[int] = None,
) -> List[Selection]:
    """Filter selections by risk profile constraints."""

    selection_cfg = risk_profile.get('selection', {})
    min_edge = float(selection_cfg.get('min_edge', 0.0))
    max_per_day = int(selection_cfg.get('max_bets_per_day', 10))
    allow_markets = set(selection_cfg.get('allow_markets', [])) or {'1x2', 'ah', 'totals'}
    allow_leagues = set(selection_cfg.get('allow_leagues', []))

    limit = max_per_day
    if max_bets is not None:
        limit = min(limit, max_bets)

    candidates: List[Selection] = []
    for market in priced_markets:
        edge = float(market.get('edge', 0.0))
        if edge < min_edge:
            continue
        market_type = str(market.get('market', '1x2'))
        if market_type not in allow_markets:
            continue
        league = str(market.get('league', ''))
        if allow_leagues and league not in allow_leagues:
            continue
        selection_name = str(market.get('selection', 'H'))
        fixture_id = int(market.get('fixture_id', 0))
        deadline_ts = int(market.get('deadline_ts', 0))
        candidates.append(
            Selection(
                fixture_id=fixture_id,
                league=league,
                market=market_type,
                selection=selection_name,
                edge=edge,
                deadline_ts=deadline_ts,
            )
        )

    candidates.sort(key=lambda s: (-s.edge, s.deadline_ts))
    return candidates[:limit]

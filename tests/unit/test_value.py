
from __future__ import annotations

from app.value.selector import Selection, select_value_bets
from app.value.staking import size_stakes


def test_select_value_bets_filters_and_sorts() -> None:
    market_data = [
        {'fixture_id': 1, 'league': 'EPL', 'market': '1x2', 'selection': 'H', 'edge': 0.05, 'deadline_ts': 10},
        {'fixture_id': 2, 'league': 'EPL', 'market': '1x2', 'selection': 'A', 'edge': 0.07, 'deadline_ts': 5},
        {'fixture_id': 3, 'league': 'LLA', 'market': 'ah', 'selection': 'AH-0.25', 'edge': 0.02, 'deadline_ts': 3},
    ]
    profile = {
        'selection': {
            'min_edge': 0.03,
            'max_bets_per_day': 2,
            'allow_markets': ['1x2'],
            'allow_leagues': ['EPL'],
        }
    }
    selections = select_value_bets(market_data, profile)
    assert [s.fixture_id for s in selections] == [2, 1]
    assert selections[0].edge >= selections[1].edge


def test_size_stakes_respects_caps() -> None:
    selections = [
        Selection(fixture_id=1, league='EPL', market='1x2', selection='H', edge=0.1, deadline_ts=1),
        Selection(fixture_id=2, league='EPL', market='1x2', selection='A', edge=0.2, deadline_ts=2),
    ]
    profile = {
        'bankroll': 1000.0,
        'kelly_fraction': 0.5,
        'per_bet_cap': 0.02,
        'per_day_cap': 0.03,
        'league_caps': {'EPL': 0.025},
        'selection': {'min_edge': 0.05, 'max_bets_per_day': 5, 'allow_markets': ['1x2'], 'allow_leagues': ['EPL']},
    }
    stakes = size_stakes(selections, profile)
    assert len(stakes) == 2
    assert sum(ticket['stake'] for ticket in stakes) <= profile['per_day_cap'] * profile['bankroll']
    assert all(ticket['stake'] <= profile['per_bet_cap'] * profile['bankroll'] for ticket in stakes)

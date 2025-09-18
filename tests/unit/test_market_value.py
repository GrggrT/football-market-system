
from __future__ import annotations

from app.market.novig import remove_vig_1x2, remove_vig_pair
from app.value.selector import Selection, select_value_bets
from app.value.staking import size_stakes


def test_remove_vig_1x2_normalises() -> None:
    probs = remove_vig_1x2({'H': 2.0, 'D': 3.5, 'A': 4.0})
    assert round(sum(probs.values()), 6) == 1.0
    assert probs['H'] > probs['A']


def test_remove_vig_pair_balances() -> None:
    probs = remove_vig_pair(1.9, 1.9)
    assert probs['over'] == probs['under'] == 0.5


def test_selector_applies_caps() -> None:
    market_data = [
        {'fixture_id': 1, 'league': 'EPL', 'market': '1x2', 'selection': 'H', 'edge': 0.05, 'deadline_ts': 1},
        {'fixture_id': 2, 'league': 'EPL', 'market': 'ah', 'selection': 'AH-0.25', 'edge': 0.02, 'deadline_ts': 2},
    ]
    profile = {
        'selection': {
            'min_edge': 0.03,
            'max_bets_per_day': 5,
            'allow_markets': ['1x2', 'ah'],
            'allow_leagues': ['EPL'],
        },
        'bankroll': 1000.0,
        'kelly_fraction': 0.5,
        'per_bet_cap': 0.02,
        'per_day_cap': 0.08,
        'league_caps': {'EPL': 0.08},
    }
    selections = select_value_bets(market_data, profile)
    assert len(selections) == 1
    tickets = size_stakes(selections, profile)
    assert tickets[0]['stake'] > 0
    assert tickets[0]['stake'] <= profile['per_bet_cap'] * profile['bankroll']


def test_staking_respects_day_cap() -> None:
    selections = [
        Selection(fixture_id=i, league='EPL', market='1x2', selection='H', edge=0.1, deadline_ts=i)
        for i in range(3)
    ]
    profile = {
        'bankroll': 1000.0,
        'kelly_fraction': 0.5,
        'per_bet_cap': 0.02,
        'per_day_cap': 0.03,
        'league_caps': {'EPL': 0.03},
        'selection': {'min_edge': 0.01, 'max_bets_per_day': 10, 'allow_markets': ['1x2'], 'allow_leagues': ['EPL']},
    }
    tickets = size_stakes(selections, profile)
    assert sum(ticket['stake'] for ticket in tickets) <= profile['per_day_cap'] * profile['bankroll']

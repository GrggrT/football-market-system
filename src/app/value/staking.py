from __future__ import annotations

from typing import Iterable, List, Mapping

from .selector import Selection


def size_stakes(selections: Iterable[Selection], risk_profile: Mapping[str, object]) -> List[dict]:
    """Apply fractional Kelly sizing subject to profile caps."""

    bankroll = float(risk_profile.get('bankroll', 1000.0))
    kelly_frac = float(risk_profile.get('kelly_fraction', 0.5))
    per_bet_cap_share = float(risk_profile.get('per_bet_cap', 0.02))
    per_day_cap_share = float(risk_profile.get('per_day_cap', 0.08))
    per_bet_cap = per_bet_cap_share * bankroll
    per_day_cap = per_day_cap_share * bankroll
    league_caps_cfg = risk_profile.get('league_caps', {}) or {}
    league_caps = {str(k): float(v) * bankroll for k, v in league_caps_cfg.items()}

    day_remaining = per_day_cap
    league_remaining = league_caps.copy()

    tickets: List[dict] = []
    for selection in selections:
        base_bet = max(0.0, selection.edge) * bankroll * kelly_frac
        stake = min(base_bet, per_bet_cap, day_remaining)
        league_cap = league_remaining.get(selection.league, per_day_cap)
        stake = min(stake, league_cap)
        if stake <= 0:
            continue
        day_remaining -= stake
        if selection.league in league_remaining:
            league_remaining[selection.league] = max(0.0, league_remaining[selection.league] - stake)
        tickets.append({
            'fixture_id': selection.fixture_id,
            'league': selection.league,
            'market': selection.market,
            'selection': selection.selection,
            'stake': round(stake, 4),
        })
        if day_remaining <= 0:
            break
    return tickets

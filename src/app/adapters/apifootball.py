
from __future__ import annotations

from typing import Any, Dict, List, Optional

from ..settings import AppSettings, get_settings
from .budget import BudgetManager
from .cache_store import FileCache, fetch_json


class ApiFootballClient:
    """API-Football adapter that honours cache-first HTTP and budgeting."""

    def __init__(
        self,
        settings: Optional[AppSettings] = None,
        *,
        budget: Optional[BudgetManager] = None,
        cache: Optional[FileCache] = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.base_url = 'https://api-football.example'
        self.budget = budget or BudgetManager(daily_limit=self.settings.daily_api_limit)
        self.cache = cache or FileCache(self.settings.cache_dir)

    def _headers(self) -> Dict[str, str]:
        return {
            'User-Agent': self.settings.user_agent,
            'X-Api-Key': 'redacted',
        }

    def get_fixtures(self, date: str) -> List[Dict[str, Any]]:
        payload = fetch_json(
            f'{self.base_url}/fixtures',
            params={'date': date},
            ttl_sec=self.settings.fixtures_ttl_sec,
            cache=self.cache,
            budget=self.budget,
            timeout=self.settings.api_timeout,
            headers=self._headers(),
            max_attempts=self.settings.retries_max_attempts,
            base_delay=self.settings.retries_base_delay_sec,
        )
        return payload.get('fixtures', [])

    def get_results(self, date: str) -> List[Dict[str, Any]]:
        payload = fetch_json(
            f'{self.base_url}/results',
            params={'date': date},
            ttl_sec=self.settings.results_ttl_sec,
            cache=self.cache,
            budget=self.budget,
            timeout=self.settings.api_timeout,
            headers=self._headers(),
            max_attempts=self.settings.retries_max_attempts,
            base_delay=self.settings.retries_base_delay_sec,
        )
        return payload.get('results', [])

    def get_odds(self, fixture_id: int) -> List[Dict[str, Any]]:
        payload = fetch_json(
            f'{self.base_url}/odds',
            params={'fixture': fixture_id},
            ttl_sec=self.settings.odds_ttl_sec,
            cache=self.cache,
            budget=self.budget,
            timeout=self.settings.api_timeout,
            headers=self._headers(),
            max_attempts=self.settings.retries_max_attempts,
            base_delay=self.settings.retries_base_delay_sec,
        )
        return payload.get('odds', [])

    def get_lineups(self, fixture_id: int) -> List[Dict[str, Any]]:
        payload = fetch_json(
            f'{self.base_url}/lineups',
            params={'fixture': fixture_id},
            ttl_sec=self.settings.lineups_ttl_sec,
            cache=self.cache,
            budget=self.budget,
            timeout=self.settings.api_timeout,
            headers=self._headers(),
            max_attempts=self.settings.retries_max_attempts,
            base_delay=self.settings.retries_base_delay_sec,
            critical=False,
        )
        return payload.get('lineups', [])

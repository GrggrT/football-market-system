from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Dict, List, Optional

from ..adapters.budget import BudgetManager
from ..db.repo import DatabaseRepo
from ..logging_utils import log_event
from ..settings import AppSettings, get_settings
from .reports import generate_daily_report

LOGGER = logging.getLogger(__name__)
BUDGET_LOGGER = logging.getLogger('budget')

ALLOCATION = {
    'fixtures_results': 12,
    'odds': 40,
    'lineups': 20,
    'buffer': 13,
}


@dataclass
class OrchestratorResult:
    mode: str
    date: str
    degraded: bool
    monitor_set_size: int
    events: List[str]


class Orchestrator:
    """Coordinate ETL, pricing, and reporting jobs."""

    def __init__(
        self,
        settings: Optional[AppSettings] = None,
        *,
        repo: Optional[DatabaseRepo] = None,
        budget: Optional[BudgetManager] = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.repo = repo or DatabaseRepo()
        self.budget = budget or BudgetManager()

    def _log(self, event: str, job_id: str, *, level: str = 'info', message: Optional[str] = None, **extra: object) -> None:
        payload = dict(extra)
        log_event(
            LOGGER,
            event,
            level=level,
            message=message,
            job_id=job_id,
            **payload,
        )
        if event.startswith('budget'):
            log_event(
                BUDGET_LOGGER,
                event,
                level=level,
                message=message,
                job_id=job_id,
                **payload,
            )

    def _log_step(self, job_id: str, *, step: str, **extra: object) -> None:
        self._log('orchestrate_step', job_id, step=step, **extra)

    @staticmethod
    def _monitor_cap(remaining: int) -> int:
        safety_buffer = 15
        calls_per_match = 2
        return max(0, (remaining - safety_buffer) // calls_per_match)

    def run(
        self,
        mode: str,
        *,
        target_date: str,
        monitor_only: bool = False,
        max_calls: Optional[int] = None,
        allow_noncritical_fallback: bool = True,
    ) -> OrchestratorResult:
        mode = mode.lower()
        if mode not in {'overnight', 't75', 'nightly'}:
            raise ValueError(f'Unknown mode: {mode}')

        start_time = time.perf_counter()
        job_id = f"{mode}-{target_date}-{int(time.time() * 1000)}"

        self.repo.apply_migrations()
        remaining = self.budget.remaining()
        degraded = remaining <= 20
        events: List[str] = []
        if degraded:
            events.append('budget_degrade')
            self._log(
                'budget_degrade',
                job_id,
                level='warning',
                message='budget threshold breached prior to run',
                mode=mode,
                remaining_budget=remaining,
            )
            events.append('orchestrate_degrade')
            self._log(
                'orchestrate_degrade',
                job_id,
                level='warning',
                mode=mode,
                remaining_budget=remaining,
            )
            if allow_noncritical_fallback:
                self.budget.mark_skip(1)

        monitor_cap = self._monitor_cap(remaining)
        if max_calls is not None:
            monitor_cap = min(monitor_cap, max_calls)
        if monitor_only:
            monitor_cap = min(monitor_cap, 5)

        self._log(
            'orchestrate_start',
            job_id,
            mode=mode,
            target_date=target_date,
            monitor_cap=monitor_cap,
            remaining_budget=remaining,
        )

        if mode == 'overnight':
            self._log_step(job_id, step='collect_fixtures', mode=mode, allocation=ALLOCATION['fixtures_results'])
            self._log_step(job_id, step='price_markets', mode=mode, allocation=ALLOCATION['odds'])
        elif mode == 't75':
            self._log_step(job_id, step='t75_refresh', mode=mode, monitor_cap=monitor_cap)
        else:
            self._log_step(job_id, step='nightly_backtest', mode=mode)

        metric = {
            'd': target_date,
            'n_bets': 0,
            'roi': 0.0,
            'clv_mean': 0.0,
            'clv_pos_share': 0.0,
            'logloss': 0.0,
            'brier': 0.0,
        }
        self.repo.upsert_daily_metric(metric)
        generate_daily_report(target_date, self.repo, self.budget)

        duration_ms = int((time.perf_counter() - start_time) * 1000)
        self._log(
            'orchestrate_complete',
            job_id,
            mode=mode,
            degraded=degraded,
            duration_ms=duration_ms,
        )
        return OrchestratorResult(
            mode=mode,
            date=target_date,
            degraded=degraded,
            monitor_set_size=monitor_cap,
            events=events,
        )


def run_orchestrator(mode: str, date: str, **kwargs: object) -> Dict[str, object]:
    orchestrator = Orchestrator()
    result = orchestrator.run(mode, target_date=date, **kwargs)
    return {
        'mode': result.mode,
        'date': result.date,
        'degraded': result.degraded,
        'monitor_set_size': result.monitor_set_size,
        'events': result.events,
    }

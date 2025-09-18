from __future__ import annotations

import logging
from typing import Dict

from fastapi import Depends, FastAPI, Header, HTTPException, Query

from ..adapters import BudgetManager
from ..db.repo import DatabaseRepo
from ..logging_utils import init_logging, log_event
from ..services.orchestrator import Orchestrator
from ..settings import AppSettings, get_settings

app = FastAPI(title="Football Pricing API")
LOGGER = logging.getLogger(__name__)


@app.on_event('startup')
def configure_logging() -> None:  # pragma: no cover - FastAPI startup hook
    init_logging()
    log_event(LOGGER, 'api_startup', message='FastAPI application started')


def get_repo() -> DatabaseRepo:
    return DatabaseRepo()


def get_budget(settings: AppSettings = Depends(get_settings)) -> BudgetManager:
    return BudgetManager(daily_limit=settings.daily_api_limit)


@app.get('/healthz')
def healthz() -> Dict[str, str]:
    log_event(LOGGER, 'api_healthz', message='health check invoked')
    return {'status': 'ok'}


@app.get('/markets/{fixture_id}')
def get_markets(fixture_id: int) -> Dict[str, object]:
    log_event(LOGGER, 'api_get_markets', fixture_id=fixture_id, message='markets requested')
    return {
        'fixture_id': fixture_id,
        'markets': {
            '1x2': {'H': 0.4, 'D': 0.3, 'A': 0.3},
            'totals': {'O2.5': 0.5, 'U2.5': 0.5},
        },
    }


@app.get('/bets/daily')
def bets_daily(
    date: str = Query(..., description='UTC date in YYYY-MM-DD'),
    repo: DatabaseRepo = Depends(get_repo),
):
    log_event(LOGGER, 'api_bets_daily', message='bets daily requested', date=date)
    return {'date': date, 'bets': repo.list_bets(date)}


@app.get('/metrics/daily')
def metrics_daily(
    date: str = Query(...),
    repo: DatabaseRepo = Depends(get_repo),
):
    log_event(LOGGER, 'api_metrics_daily', message='metrics daily requested', date=date)
    return {'date': date, 'metrics': repo.list_metrics(date)}


@app.post('/jobs/{job_name}')
def trigger_job(
    job_name: str,
    admin_token: str = Header(..., alias='X-Admin-Token'),
    settings: AppSettings = Depends(get_settings),
) -> Dict[str, object]:
    if admin_token != settings.admin_token:
        log_event(LOGGER, 'api_job_auth_failed', level='warning', message='invalid admin token', job=job_name)
        raise HTTPException(status_code=401, detail='invalid admin token')
    if job_name not in {'retrain', 'calibrate', 'backtest'}:
        log_event(LOGGER, 'api_job_unknown', level='warning', message='unknown job', job=job_name)
        raise HTTPException(status_code=404, detail='unknown job')
    orchestrator = Orchestrator(settings=settings)
    result = orchestrator.run('nightly', target_date='today')
    log_event(LOGGER, 'api_job_triggered', message='job triggered', job=job_name)
    return {'status': 'queued', 'job': job_name, 'result': result.__dict__}

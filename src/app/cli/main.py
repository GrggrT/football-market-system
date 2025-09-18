from __future__ import annotations

import json
import logging
from datetime import date as date_cls
from typing import Optional
from uuid import uuid4

import typer

from ..adapters import BudgetManager
from ..logging_utils import init_logging, log_event
from ..services.backtest import run_backtest
from ..services.orchestrator import Orchestrator, run_orchestrator
from ..services.reports import generate_daily_report
from ..settings import get_settings

init_logging()
app = typer.Typer(help="Football market pricing CLI")
LOGGER = logging.getLogger(__name__)


def _safe_execute(func, *args, **kwargs):
    trace_id = uuid4().hex
    try:
        return func(*args, **kwargs)
    except Exception as exc:  # pragma: no cover - defensive
        log_event(
            LOGGER,
            'error',
            level='error',
            message=str(exc),
            error_code=exc.__class__.__name__,
            trace_id=trace_id,
        )
        typer.secho(f"Error: {exc}", fg=typer.colors.RED)
        raise typer.Exit(code=1) from exc


@app.callback()
def main_callback(ctx: typer.Context) -> None:
    """Initialise logging for every CLI invocation."""
    log_event(LOGGER, 'cli_invoked', message='CLI invoked', command_path=ctx.command_path)


@app.command()
def collect_odds(
    snapshot: str = typer.Option('open', '--snapshot'),
    date: str = typer.Option('today'),
    max_calls: Optional[int] = typer.Option(None, '--max-calls'),
) -> None:
    payload = {'command': 'collect_odds', 'snapshot': snapshot, 'date': date, 'max_calls': max_calls}
    typer.echo(json.dumps(payload))
    log_event(LOGGER, 'cli_collect_odds', message='collect odds executed', **payload)


@app.command()
def build_features(
    date: str = typer.Option('today'),
    allow_stale_cache: bool = typer.Option(False, '--allow-stale-cache'),
) -> None:
    payload = {'command': 'build_features', 'date': date, 'allow_stale_cache': allow_stale_cache}
    typer.echo(json.dumps(payload))
    log_event(LOGGER, 'cli_build_features', message='build features executed', **payload)


@app.command()
def train(league: str, season: str) -> None:
    payload = {'command': 'train', 'league': league, 'season': season}
    typer.echo(json.dumps(payload))
    log_event(LOGGER, 'cli_train', message='train executed', **payload)


@app.command()
def price(league: str, date: str, markets: str = '1x2,ah,totals') -> None:
    payload = {'command': 'price', 'league': league, 'date': date, 'markets': markets}
    typer.echo(json.dumps(payload))
    log_event(LOGGER, 'cli_price', message='price executed', **payload)


@app.command()
def calibrate(league: str, market: str) -> None:
    payload = {'command': 'calibrate', 'league': league, 'market': market}
    typer.echo(json.dumps(payload))
    log_event(LOGGER, 'cli_calibrate', message='calibrate executed', **payload)


@app.command()
def select(profile: str, date: str, monitor_only: bool = typer.Option(False, '--monitor-only')) -> None:
    payload = {'command': 'select', 'profile': profile, 'date': date, 'monitor_only': monitor_only}
    typer.echo(json.dumps(payload))
    log_event(LOGGER, 'cli_select', message='select executed', **payload)


@app.command()
def stake(date: str, kelly_frac: float) -> None:
    payload = {'command': 'stake', 'date': date, 'kelly_frac': kelly_frac}
    typer.echo(json.dumps(payload))
    log_event(LOGGER, 'cli_stake', message='stake executed', **payload)


@app.command('daily-report')
def daily_report(date: str) -> None:
    settings = get_settings()
    repo = Orchestrator(settings=settings).repo
    budget = BudgetManager()
    report = _safe_execute(generate_daily_report, date, repo, budget)
    typer.echo(json.dumps(report))
    log_event(LOGGER, 'cli_daily_report', message='daily report generated', date=date, report_path=f'daily_{date}.json')


@app.command()
def backtest(league: str, from_: str = typer.Option(..., '--from'), to: str = typer.Option(..., '--to')) -> None:
    result = run_backtest(league, from_, to)
    typer.echo(json.dumps(result))
    log_event(LOGGER, 'cli_backtest', message='backtest executed', league=league, start=from_, end=to)


@app.command()
def orchestrate(
    mode: str,
    date: str = typer.Option('today'),
    monitor_only: bool = False,
    max_calls: Optional[int] = None,
    budget_allow_noncritical_fallback: bool = typer.Option(True, '--budget-allow-noncritical-fallback'),
) -> None:
    today = date_cls.today().isoformat() if date == 'today' else date
    result = _safe_execute(
        run_orchestrator,
        mode,
        today,
        monitor_only=monitor_only,
        max_calls=max_calls,
        allow_noncritical_fallback=budget_allow_noncritical_fallback,
    )
    typer.echo(json.dumps(result))
    log_event(
        LOGGER,
        'cli_orchestrate',
        message='orchestrate executed',
        mode=mode,
        date=today,
        monitor_only=monitor_only,
        max_calls=max_calls,
        allow_noncritical_fallback=budget_allow_noncritical_fallback,
    )


if __name__ == '__main__':
    app()

ROLE: Senior Python engineer. TARGET: Implement the repo exactly as specified below.
RULES:
- Generate all files and folders exactly as in Repository Layout.
- Use Python 3.11; pin dependencies in pyproject.toml.
- All CLI commands must exist and run without crashing (stubs permitted) and exit non-zero on failure.
- Store all timestamps as UTC epoch seconds (integers) and ensure logging for every command.
- Write JSON logs into logs/ with the key schema defined below.
- Provide type hints and docstrings for public functions/classes.
- Enforce daily API budget of 100 calls using cache-first HTTP with ./cache directory.
- All paths are relative to repo root; Windows Task Scheduler MUST set Start in to repo root.
DELIVERABLES:
- Complete repository scaffold, migrations, CLI/API stubs, tests, Makefile, Dockerfile, docker-compose.yml, systemd units, risk profiles, documentation.
- The command string "make setup && make migrate && make test" must succeed once implementation is complete.

BUDGET & STORAGE RULES:
- Daily API budget: hard cap = 100 requests/day tracked via BudgetManager (./cache/budget.json).
- All HTTP requests go through cache-first wrapper using ETag/Last-Modified; budget decremented only on cache miss 200 responses.
- If budget is exhausted, skip non-critical steps, log warning (event=budget_degrade), never exceed cap.
- SQLite database path: ./models.db. Cache directory: ./cache. Reports directory: ./reports.

---

# Football Market Pricing & Execution System — Technical Specification

## 1. Vision and Objectives
1. Produce 1X2, Asian Handicap, and Totals prices from per-league Dixon–Coles score distributions.
2. Calibrate probabilities to no-vig closing odds via Platt/Isotonic curves per league/market.
3. Select and stake value bets with configurable risk profiles and liquidity controls (fractional Kelly with caps).
4. Track CLV (live & close), compute daily KPIs (ROI, CLV%, LogLoss, Brier), publish reports.
5. Orchestrate overnight and T-75 recomputations plus nightly backtests/calibration refresh.
6. Deliver CLI/API tooling, structured logging, CI/CD, Docker/Systemd deployment assets.

## 2. Repository Layout
- .env.example, Makefile, pyproject.toml
- configs/settings.example.toml, configs/risk_profiles/*.yml
- db/migrations/001_schema_core.sql, db/migrations/002_indexes.sql
- docs/TECHNICAL_SPEC.md, docs/API.md, docs/RUNBOOKS.md, docs/ARCHITECTURE.md
- src/app/
  - settings.py, logging_cfg.json
  - adapters/ (apifootball.py, footballdata.py)
  - db/ (base.py, models.py, repo.py)
  - features/ (build_team_daily.py, build_match_features.py, lineups_ingest.py)
  - model/ (dixon_coles.py, pricing.py, calibration.py)
  - market/ (novig.py, odds_ingest.py)
  - value/ (selector.py, staking.py)
  - services/ (clv.py, reports.py, backtest.py, orchestrator.py)
  - web/api.py
  - cli/main.py
- scripts/ (daily_predict.sh|ps1, recompute_t75.sh|ps1)
- tests/unit, tests/integration, tests/golden_data
- cache/
- models.db
- reports/

### Recommended .gitignore (add to repo root)
models.db
/cache/
/logs/
/reports/
__pycache__/
*.pyc
.env

## 3. Architecture and Conventions
- Dependencies pinned in pyproject.toml; runtime Python 3.11.
- Persistence: SQLite database at sqlite:///models.db with optional Postgres via SQLAlchemy URL override.
- Cache directory: ./cache storing JSON responses (body, headers, etag, last_modified, timestamp).
- Logging JSON schema keys: ts, level, event, league, fixture_id, market, selection, odds, p_model, edge, job_id, duration_ms.
- Timestamp convention: UTC epoch seconds for all stored integers; report dates formatted YYYY-MM-DD.
- Database columns: fixture_id integer, league text, season text.
- Market conventions: market in {1x2, ah, totals}; selection = H/D/A, AH±handicap (e.g. AH-0.25), Oline/Uline (e.g. O2.5).
- No-vig logic: 1x2 probabilities normalised to sum 1; AH/Totals pairs scaled so over+under=1.
- HTTP retries: httpx + tenacity with max_attempts=5 and exponential backoff (base 0.5 sec).
- CLI exit codes: 0 success, non-zero failure; log structured JSON for errors.

## 4. Configuration Samples
### .env.example entries
APIFOOTBALL_KEY=changeme
DATABASE_URL=sqlite:///models.db
HTTP_TIMEOUT=30
DAILY_API_LIMIT=100
USER_AGENT=football-market-system/1.0
ADMIN_TOKEN=changeme
CACHE_DIR=./cache
CACHE_TTL_FIXTURES_SEC=43200
CACHE_TTL_RESULTS_SEC=86400
CACHE_TTL_ODDS_SEC=1800
CACHE_TTL_LINEUPS_SEC=3600

### configs/settings.example.toml highlights
[general] timezone = "UTC", default_risk_profile = "configs/risk_profiles/balanced.yml"
[leagues] allow = ["EPL", "LLA", "BUN", "SA", "L1"]
[rate_limits] requests_per_min = 60, burst = 30
[schedule] overnight = "01:00", nightly_backtest = "02:00"
[retries] max_attempts = 5, base_delay_sec = 0.5
[budget] daily_limit = 100, hard_fail_on_exceed = true
[cache] dir = "./cache", fixtures_ttl_sec = 43200, results_ttl_sec = 86400, odds_ttl_sec = 1800, lineups_ttl_sec = 3600, etag_enabled = true

### configs/risk_profiles/balanced.yml keys
bankroll 1000.0
kelly_fraction 0.5
per_bet_cap 0.02
per_day_cap 0.08
league_caps: EPL 0.04, LLA 0.04
liquidity: min_limit_eur 100, slippage_pct 0.015
selection: min_edge 0.03, max_bets_per_day 25, allow_markets [1x2, ah, totals], allow_leagues [EPL, LLA, BUN, SA, L1]

## 5. Database and ORM
- Apply migrations 001_schema_core.sql and 002_indexes.sql exactly as specified.
- bets.exec_status valid values: intended, placed, skipped, limited. On settlement set odds_close, clv_pct, clv_prob_delta, result, settled_ts.
- All timestamps saved as UTC epoch seconds; odds/probabilities stored as REAL and rounded to 4 decimals in reports.
- SQLAlchemy models in src/app/db/models.py must mirror schema; src/app/db/repo.py exposes CRUD helpers (upsert snapshots, log bets, update CLV, fetch metrics).

## 6. Budget and Cache Modules
- BudgetManager (src/app/adapters/budget.py) persists counters in ./cache/budget.json and provides reset_if_new_day, remaining, can_spend, spend, mark_skip.
- FileCache (src/app/adapters/cache_store.py) stores response body, headers, etag, last_modified, timestamp keyed by method+url+params hash.
- fetch_json(endpoint, params, ttl_sec, critical=True) performs cache lookup, budget check, conditional request, tenacity retry. Only this helper may perform HTTP calls.
- Adapters must use fetch_json and respect critical flag to allow graceful degradation.

## 7. Feature Engineering
- build_team_daily.py: compute rolling form, goals for/against windows, rest days, congestion, xG proxies, injury counts; persist per team/day.
- build_match_features.py: merge team features into match-level records, compute diffs, attach priors, persist per fixture.
- lineups_ingest.py: fetch lineups for monitor set, compute positional impact weights, update features/logs.

## 8. Modelling and Pricing
- dixon_coles.py: train per league with time decay, store parameters as JSON per league/season.
- pricing.py: convert score matrix to 1X2/AH/Totals probabilities and fair odds (handle push cases).
- calibration.py: fit/apply Platt and Isotonic calibration per league/market using no-vig closing odds, persist joblib profiles.

## 9. Value Selection and Staking
- selector.py: compute edge = p_model_cal - 1/odds_market, enforce deadlines, liquidity gates, league allowlist, max bets per day; return sorted selections and monitor set.
- staking.py: apply fractional Kelly with per-bet/day/league caps from risk profile; ensure min edge and liquidity requirements satisfied.

## 10. CLV and Reporting
- clv.py: functions clv_pct(odds_placed, odds_close) and clv_prob_delta plus helpers to update bets and append clv_logs entries.
- reports.py: output reports/daily_DATE.json and reports/daily_DATE.csv with ROI, CLV, LogLoss, Brier, api_budget usage.
- backtest.py: rolling backtests (time-based CV), evaluate LogLoss/Brier, compare against synthetic closing odds; optionally store results in backtest tables.

## 11. Orchestration
- Modes: overnight, t75, nightly. Each mode must evaluate remaining budget before external calls.
- Overnight identifies monitor_set (top fixtures by expected edge). t75 updates only monitor_set.
- Ensure idempotent processing: safe re-runs, structured logging, job identifiers.
- When remaining budget is below threshold (e.g. 20 calls), skip non-critical steps and log event=budget_degrade with context.

**Suggested allocation (fits DAILY_API_LIMIT=100):**
- Fixtures/Results: **12** calls (batch by date/league, cache 12-24h)
- Odds (open/close): **40-50** calls (only prioritized leagues/markets)
- Lineups (T-75): **20-25** calls (only monitor_set)
- Buffer/Retries: **13-20** calls (network hiccups/retries)

If `remaining_budget <= 20` trigger **degrade**: skip non-critical steps, update only monitor_set, prefer close snapshots over live, always emit the daily report with `api_budget` section and log `event=budget_degrade`.

**Monitor set sizing (deterministic under budget)**
Let:
- `R` = remaining_budget_before_T75
- `B` = safety_buffer (default **15**)
- `C` = calls_per_match_T75 (default **2**: lineups + odds refresh)

```
max_monitor = max(0, floor((R - B) / C))
```

Pick top-N fixtures by `expected_edge * liquidity_score`, with `N = min(max_monitor, planned_monitor_cap)`.
## 12. CLI (Typer) Commands
collect-odds --snapshot open|live|close --date YYYY-MM-DD --max-calls N
build-features --date YYYY-MM-DD [--allow-stale-cache]
train --league LEAGUE --season SEASON
price --league LEAGUE --date YYYY-MM-DD --markets 1x2,ah,totals
calibrate --league LEAGUE --market MARKET
select --profile PATH --date YYYY-MM-DD [--monitor-only]
stake --date YYYY-MM-DD --kelly-frac FLOAT
daily-report --date YYYY-MM-DD
backtest --league LEAGUE --from YYYY-MM-DD --to YYYY-MM-DD
orchestrate --mode overnight|t75|nightly --date YYYY-MM-DD

Sample usage:
make setup && make migrate
python -m app.cli.main orchestrate --mode overnight --date today
python -m app.cli.main orchestrate --mode t75 --date today
python -m app.cli.main daily-report --date today

## 13. FastAPI Endpoints
- GET /healthz
- GET /markets/{fixture_id}
- GET /bets/daily?date=YYYY-MM-DD
- GET /metrics/daily?date=YYYY-MM-DD
- POST /jobs/retrain, /jobs/calibrate, /jobs/backtest (admin token header) to trigger orchestrator jobs.

## 14. Scripts
- scripts/daily_predict.* orchestrate overnight and nightly modes.
- scripts/recompute_t75.* orchestrate t75 window.
- Scripts must log JSON and propagate exit status.

## 15. Docker and Deployment
- Dockerfile: multi-stage Python 3.11 slim, install dependencies, copy repo, run as non-root user, expose 8080, add TCP healthcheck.
- docker-compose.yml: service app, read_only root, tmpfs /tmp, bind mounts ./models.db, ./cache, ./logs, ./reports, environment from .env.
- Systemd units: deploy/systemd/app.service and app.timer (or daily predict service/timer) to run uvicorn and scheduled jobs. deploy/install-systemd.sh installs units to /etc/systemd/system, reloads daemon, enables services.

## 16. Testing and Coverage
- tests/unit: BudgetManager reset, FileCache ETag behaviour, pricing stub, selector caps, staking math, CLV calculations.
- tests/integration: overnight + t75 simulation with DAILY_API_LIMIT=3 ensuring graceful degradation.
- Coverage threshold: 85 percent enforced by pytest-cov.
- mypy applied to src/app.

**Budget tests**
- `test_budget_manager_resets_daily()` — новый день сбрасывает счётчик.
- `test_cache_etag_last_modified()` — 304 не тратит бюджет, обновляет `ts`.
- `test_fetch_json_respects_budget_and_returns_stale_on_noncritical()` — при нехватке бюджета для non-critical возвращает stale из кеша.
- `test_integration_over_budget()` — DAILY_API_LIMIT=3: overnight + t75 не превышают лимит, логируют `event=budget_degrade`, завершаются без падений.
- `test_budget_never_exceeds_cap()` — суммарные 200-ответы <= DAILY_API_LIMIT.

## 17. CI/CD Requirements
- GitHub Actions workflow with jobs: lint (ruff, mypy, pre-commit), tests (pytest matrix 3.10-3.12 with coverage + Codecov upload), docker (buildx push to GHCR). Optionally bandit security scan.
- Cache pip dependencies using hashed dependency path.

## 18. Makefile Targets
setup (venv, pip install, pre-commit install)
migrate (apply sqlite migration scripts)
lint, test, coverage
overnight DATE=YYYY-MM-DD
t75 DATE=YYYY-MM-DD
report DATE=YYYY-MM-DD
api (run uvicorn)
docker-build (build image)

## 19. Code Generation Tasks for Codex
1. Create repository scaffold exactly as outlined (files with docstrings/pass where needed).
2. Implement migrations 001_schema_core.sql and 002_indexes.sql.
3. Build SQLAlchemy models matching the schema and repository helpers.
4. Implement BudgetManager, FileCache, fetch_json wrapper, and integrate into adapters.
5. Add Typer CLI stubs for all commands with logging and exit codes.
6. Implement FastAPI stubs returning JSON structures and logging actions.
7. Configure logging (logging_cfg.json) and ensure CLI/API configure logging.
8. Provide pytest unit/integration tests and golden data fixtures.
9. Add GitHub Actions workflow, Dockerfile, docker-compose, systemd units, Makefile, documentation (README, API, RUNBOOKS, ARCHITECTURE).
10. Ensure make setup, make migrate, make test run successfully.

## 20. Acceptance Tests
- pytest -k test_budget_never_exceeds_cap (aggregate budget_spend logs and ensure total 200 responses <= DAILY_API_LIMIT).
- pytest -k test_calibration_improves_logloss: verifies calibrated metrics improve vs raw on golden data.
- pytest -k test_selector_respects_caps: ensures selector obeys per-bet/day/league caps.
- pytest -k test_cli_orchestrate_modes: runs CLI orchestrate overnight, t75, nightly and checks exit codes/log entries.
- pytest -k test_clv_pipeline: simulates bet settlement and confirms clv_pct stored.
- pytest -k test_budget_manager_resets_daily.
- pytest -k test_cache_etag_last_modified.
- pytest -k test_fetch_json_budget_behaviour.
- pytest -k test_integration_over_budget (overnight + t75 with DAILY_API_LIMIT=3 logs event=budget_degrade and completes without exceeding cap).

## 21. Reporting and Monitoring Notes
- Daily reports must expose API budget usage (spent, remaining, non_critical_skipped) plus CLV/ROI/LogLoss/Brier.
- CLV logs capture live odds updates; final CLV stored upon bet settlement.
- Logging must include job identifiers and duration_ms for orchestrated tasks.

## 22. Documentation Checklist
- README: include Quick Start noting SQLite at ./models.db, cache ./cache, reports ./reports, and Task Scheduler Start in repo root.
- API.md: endpoint descriptions, sample request/response, auth token header.
- RUNBOOKS: add budget playbook (adjust monitor_set, use --monitor-only, reset ./cache/budget.json at new day).
- ARCHITECTURE.md: component/data flow description or diagrams.

**Windows Task Scheduler note**
Program: powershell.exe
Args: -ExecutionPolicy Bypass -File "C:\path\to\repo\scripts\daily_predict.ps1"
**Start in: C:\path\to\repo (MUST be repo root)** - DB (./models.db), cache (./cache), logs, and reports use relative paths.

---
Codex must now generate the full repository scaffold (with stubs) adhering to this specification.

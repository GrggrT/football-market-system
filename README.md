# Football Market Pricing & Execution System

This repository scaffolds a market-aware football pricing and execution platform with deterministic budgeting and logging.

## Quick Start

1. Run `make setup` to install dependencies.
2. Copy `.env.example` to `.env` and tailor settings.
3. Apply migrations with `make migrate`.
4. Execute the suite via `make test` (enforces 85% coverage).
5. (Optional) Install hooks with `pre-commit install` and run `pre-commit run --all-files` before committing.

### Key Commands

- `python -m app.cli.main orchestrate --mode overnight --date today`
- `python -m app.cli.main orchestrate --mode t75 --date today`
- `python -m app.cli.main daily-report --date today`

## Quality Checks

- CI enforces `pytest --cov=src/app --cov-fail-under=85`.
- Run `pre-commit run --all-files` locally before commits (ruff, mypy, bandit, detect-secrets).

### Logging & Monitoring

- Logging initialises automatically; inspect `logs/app.log` for general events and `logs/budget.log` for budget spend/degrade entries.
- Example CLI run (logs appended automatically):
  ```bash
  python -m app.cli.main orchestrate --mode overnight --date today
  ```
- Example API launch:
  ```bash
  uvicorn app.web.api:app --host 0.0.0.0 --port 8080
  ```
  Tail the logs while the API runs:
  ```bash
  tail -f logs/app.log logs/budget.log
  ```

### Artefact Locations

- Database: `./models.db`
- Cache: `./cache`
- Reports: `./reports`
- Logs: `./logs/app.log` (application), `./logs/budget.log` (budget events)
- Health endpoint: `GET /healthz` (also used by Docker healthcheck)

> On Windows Task Scheduler ensure **Start in** points to the repository root so relative paths resolve correctly.

Refer to `docs/` for detailed API, runbooks, DoR/DoD checklists, and architecture notes.

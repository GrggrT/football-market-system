# Runbooks

## Budget Management
- Monitor `logs/app.log` and `logs/budget.log` for `event=budget_degrade` or `event=budget_spend`.
- Use `python -m app.cli.main orchestrate --mode t75 --monitor-only` when budget nears depletion.
- Reset `cache/budget.json` at the start of a new UTC day if the service was offline.

## Cache Maintenance
- Cached payloads live in `./cache`. They can be purged safely; the system will rehydrate on demand.
- Verify cache freshness by checking the `ts` field in cache JSON blobs when troubleshooting stale data.

## Systemd Operations
- Install/refresh units with `deploy/install-systemd.sh` (requires sudo).
- Key units:
  - `app.service`: FastAPI API (continuous service).
  - `app-overnight.timer` → `app-overnight.service`: overnight + T-75 runs at 01:00 UTC.
  - `app-nightly.timer` → `app-nightly.service`: nightly backtest/report at 02:00 UTC.
- Validate timers via `systemctl list-timers '*app-*'` and inspect logs with `journalctl -u app-overnight.service`.

## Docker Operations
- Build: `docker build -t football-market-system:latest .`
- Run (dev): `docker-compose up -d` (service restarts with `unless-stopped`).
- Health: container exposes `/healthz`; the Docker healthcheck uses `curl -fS http://127.0.0.1:8080/healthz`.
- Logs: `docker logs <container>` should emit structured JSON consistent with `logging_cfg.json`.

## Incident Response
1. Identify failing job via structured logs (`job_id`).
2. Re-run the CLI command with conservative options (e.g. `--monitor-only`).
3. Re-emit the daily report with `python -m app.cli.main daily-report --date YYYY-MM-DD`.

## Log Rotation & Channels
- Logs rotate via `RotatingFileHandler` with `maxBytes=1MB`, `backupCount=3`.
- Budget events stream to `logs/budget.log` using the dedicated `budget` logger.
- Force rotation by running orchestrations repeatedly and confirming new `app.log.N` files.

## Rollback
- **Database**: preserve pre-migration copy of `models.db`; to rollback stop services, replace file, restart.
- **Docker image**: `docker image ls`, select prior tag, `docker-compose down && docker pull <tag> && docker-compose up -d`.
- Post-rollback, confirm healthcheck and smoke CLI commands (`orchestrate`, `daily-report`).

## DoR / DoD Reference
- Definition of Ready / Done checklists live in `docs/DOR_DOD.md`. Review before kickoff and release sign-off.

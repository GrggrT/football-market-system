# Definition of Ready (DoR) and Definition of Done (DoD)

## Definition of Ready
- Product specification reviewed and signed off in `docs/TECHNICAL_SPEC.md`.
- Environment variables defined (`.env`) and secrets available via secret manager or CI vault.
- Acceptance tests / KPIs captured in issue ticket and mapped to pytest markers.
- Data fixtures or API contracts validated against staging endpoints.
- Observability requirements identified (budget logging, job IDs, report destinations).
- Pre-commit hooks planned (ruff/mypy/bandit/detect-secrets).

## Definition of Done
- Code merged with passing CI (lint, type-check, tests, security scans) and coverage ≥ 85%.
- Structured logging proven in lower environment and budget metrics visible in `logs/budget.log`.
- CLI flows exercised (`make setup && make migrate && make test` plus orchestrate/daily-report smoke).
- Docker image builds and healthcheck passes locally; compose stack respects restart policy.
- Systemd units installed/enabled (overnight + nightly timers) with runbook steps updated.
- Documentation updated: README Quick Start/Quality & Logging, Runbooks (rotation, rollback), API references, and DoR/DoD artifacts.

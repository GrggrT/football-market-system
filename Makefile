.PHONY: setup migrate lint test api overnight t75 report docker-build

# Resolve a working Python interpreter across environments
PY := $(shell command -v python || command -v python3)
VENV_DIR := .venv
VENVPY := $(VENV_DIR)/bin/python

setup:
	@echo "Creating virtualenv at $(VENV_DIR) if missing"
	@[ -x $(VENVPY) ] || $(PY) -m venv $(VENV_DIR)
	@echo "Upgrading pip in venv"
	@$(VENVPY) -m pip install -U pip setuptools wheel
	@echo "Installing project in editable mode using $(VENVPY)"
	@$(VENVPY) -m pip install -e .[dev] --no-input


migrate:
	@echo "Applying SQLite migrations"
	@$(VENVPY) -m app.db.repo --apply

lint:
	@ruff check src tests
	@$(VENVPY) -m mypy src/app

test:
	@$(VENVPY) -m pytest

api:
	@$(VENVPY) -m uvicorn app.web.api:app --port 8080 --reload

overnight:
	@python -m app.cli.main orchestrate --mode overnight --date $${DATE}

t75:
	@python -m app.cli.main orchestrate --mode t75 --date $${DATE}

report:
	@python -m app.cli.main daily-report --date $${DATE}

docker-build:
	@docker build -t football-market-system:latest .

#!/usr/bin/env bash
set -euo pipefail
python -m app.cli.main orchestrate --mode overnight --date "${1:-today}"
python -m app.cli.main orchestrate --mode nightly --date "${1:-today}"

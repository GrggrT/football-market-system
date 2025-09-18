#!/usr/bin/env bash
set -euo pipefail
python -m app.cli.main orchestrate --mode t75 --date "${1:-today}" --monitor-only

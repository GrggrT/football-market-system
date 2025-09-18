from __future__ import annotations

import json
import logging
import logging.config
from pathlib import Path
from typing import Optional
import time


def init_logging(config_path: Optional[str | Path] = None) -> None:
    """Initialize logging from JSON config file.

    Ensures the logs directory exists, then applies dictConfig.
    Safe to call multiple times.
    """
    # Resolve default path relative to repo root
    if config_path is None:
        # src/app/logging_cfg.json → repo_root/src/app/logging_cfg.json
        here = Path(__file__).resolve().parent
        config_path = here / "logging_cfg.json"

    path = Path(config_path)
    try:
        # Make sure logs directory exists if referenced by handlers
        logs_dir = Path("logs")
        logs_dir.mkdir(parents=True, exist_ok=True)
        cfg = json.loads(path.read_text(encoding="utf-8"))
        logging.config.dictConfig(cfg)
    except Exception as exc:  # pragma: no cover - defensive
        logging.basicConfig(level=logging.INFO)
        logging.getLogger(__name__).warning("fallback_basic_logging: %s", exc)


# Backwards-compatible alias
setup_logging = init_logging


def log_event(logger: logging.Logger, event: str, *, level: str = "info", **kwargs: object) -> None:
    """Emit a structured JSON log with standard keys.

    - ts: UTC epoch seconds
    - level: INFO/ERROR/...
    - event: event name
    Additional context is merged from kwargs.
    """
    payload = {
        "ts": int(time.time()),
        "level": level.upper(),
        "event": event,
    }
    payload.update(kwargs)
    method = getattr(logger, level.lower(), logger.info)
    method(json.dumps(payload))

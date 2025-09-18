from __future__ import annotations

import io
import json
import logging

from app.logging_utils import JsonFormatter, init_logging, log_event


def test_json_formatter_contains_expected_keys() -> None:
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())
    logger = logging.getLogger('test_json_formatter')
    logger.handlers = [handler]
    logger.propagate = False

    log_event(logger, 'test_event', message='hello', league='EPL', fixture_id=42, edge=0.12)
    output = stream.getvalue().strip()
    record = json.loads(output)
    for key in ['ts', 'level', 'event', 'message', 'league', 'fixture_id', 'edge']:
        assert key in record
    assert record['event'] == 'test_event'
    assert record['message'] == 'hello'


def test_setup_logging_idempotent(tmp_path) -> None:
    init_logging()  # first call should succeed
    init_logging()  # second call should be a no-op
    logger = logging.getLogger('test_setup_logging')
    log_event(logger, 'log_once', message='test message')

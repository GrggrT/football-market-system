from __future__ import annotations

import json
import time
from pathlib import Path

import httpx
from httpx import Response

from app.adapters.budget import BudgetManager
from app.adapters.cache_store import FileCache, fetch_json
from app.logging_utils import setup_logging


def _cache_key(endpoint: str, params: dict | None = None) -> str:
    params = params or {}
    return f"{endpoint}|{json.dumps(params, sort_keys=True)}"


def test_budget_manager_resets_daily(tmp_path: Path) -> None:
    storage = tmp_path / 'budget.json'
    manager = BudgetManager(storage_path=storage, daily_limit=5)
    assert manager.can_spend(5)
    manager.spend(5)
    assert manager.remaining() == 0
    content = json.loads(storage.read_text(encoding='utf-8'))
    content['day'] = '1900-01-01'
    storage.write_text(json.dumps(content), encoding='utf-8')
    manager.reset_if_new_day()
    assert manager.remaining() == 5


def test_file_cache_touch_updates_timestamp(tmp_path: Path) -> None:
    cache = FileCache(tmp_path)
    key = 'test'
    cache.set(key, {'value': 1}, {'ETag': 'abc'})
    entry = cache.get(key, ttl_sec=10)
    assert entry is not None
    old_ts = entry.timestamp
    time.sleep(0.01)
    cache.touch(key)
    refreshed = cache.get(key, ttl_sec=10)
    assert refreshed is not None and refreshed.timestamp >= old_ts


def test_fetch_json_budget_behaviour(tmp_path: Path) -> None:
    storage = tmp_path / 'budget.json'
    cache_dir = tmp_path / 'cache'
    cache = FileCache(cache_dir)
    budget = BudgetManager(storage_path=storage, daily_limit=5)

    def handler(request: httpx.Request) -> Response:
        if request.headers.get('If-None-Match') == 'abc':
            return Response(304, request=request)
        return Response(200, json={'value': 42}, headers={'ETag': 'abc'}, request=request)

    client = httpx.Client(base_url='https://example.test', transport=httpx.MockTransport(handler))
    try:
        first = fetch_json('https://example.test/resource', cache=cache, budget=budget, client=client)
        second = fetch_json('https://example.test/resource', cache=cache, budget=budget, client=client)
        assert first == second == {'value': 42}
        snapshot = budget.snapshot()
        assert snapshot.spent == 1
    finally:
        client.close()


def test_fetch_json_budget_logs(tmp_path: Path, caplog) -> None:
    setup_logging()
    storage = tmp_path / 'budget.json'
    cache_dir = tmp_path / 'cache'
    cache = FileCache(cache_dir)
    budget = BudgetManager(storage_path=storage, daily_limit=1)

    def handler(request: httpx.Request) -> Response:
        return Response(200, json={'value': 42}, headers={'ETag': 'abc'}, request=request)

    client = httpx.Client(base_url='https://example.test', transport=httpx.MockTransport(handler))
    try:
        caplog.clear()
        caplog.set_level('INFO', logger='budget')
        fetch_json('https://example.test/resource', cache=cache, budget=budget, client=client, ttl_sec=60)
        fetch_json('https://example.test/resource', cache=cache, budget=budget, client=client, ttl_sec=60)
        events = [getattr(record, 'event', None) for record in caplog.records]
        assert 'budget_spend' in events
        assert 'budget_degrade' in events
    finally:
        client.close()


def test_fetch_json_updates_timestamp_on_304(tmp_path: Path) -> None:
    setup_logging()
    storage = tmp_path / 'budget.json'
    cache = FileCache(tmp_path / 'cache')
    budget = BudgetManager(storage_path=storage, daily_limit=5)
    state = {'count': 0}

    def handler(request: httpx.Request) -> Response:
        if state['count'] == 0:
            state['count'] += 1
            return Response(200, json={'value': 7}, headers={'ETag': 'abc'}, request=request)
        return Response(304, request=request)

    client = httpx.Client(base_url='https://example.test', transport=httpx.MockTransport(handler))
    try:
        endpoint = 'https://example.test/resource'
        fetch_json(endpoint, cache=cache, budget=budget, client=client, ttl_sec=60)
        cache_key = _cache_key(endpoint)
        entry_before = cache.get(cache_key, ttl_sec=60)
        assert entry_before is not None
        time.sleep(0.01)
        fetch_json(endpoint, cache=cache, budget=budget, client=client, ttl_sec=60)
        entry_after = cache.get(cache_key, ttl_sec=60)
        assert entry_after is not None
        assert entry_after.timestamp > entry_before.timestamp
        snapshot = budget.snapshot()
        assert snapshot.spent == 1
    finally:
        client.close()


def test_fetch_json_noncritical_5xx_uses_cache(tmp_path: Path) -> None:
    setup_logging()
    storage = tmp_path / 'budget.json'
    cache = FileCache(tmp_path / 'cache')
    budget = BudgetManager(storage_path=storage, daily_limit=5)
    state = {'count': 0}

    def handler(request: httpx.Request) -> Response:
        if state['count'] == 0:
            state['count'] += 1
            return Response(200, json={'value': 99}, headers={'ETag': 'abc'}, request=request)
        return Response(502, request=request)

    client = httpx.Client(base_url='https://example.test', transport=httpx.MockTransport(handler))
    try:
        endpoint = 'https://example.test/resource'
        fresh = fetch_json(endpoint, cache=cache, budget=budget, client=client, ttl_sec=60)
        stale = fetch_json(endpoint, cache=cache, budget=budget, client=client, ttl_sec=60)
        assert stale == fresh
        snapshot = budget.snapshot()
        assert snapshot.spent == 1
        assert snapshot.skipped == 1
    finally:
        client.close()


def test_fetch_json_retry_exhausted_returns_cache(tmp_path: Path) -> None:
    setup_logging()
    storage = tmp_path / 'budget.json'
    cache = FileCache(tmp_path / 'cache')
    budget = BudgetManager(storage_path=storage, daily_limit=5)

    def success_handler(request: httpx.Request) -> Response:
        return Response(200, json={'value': 123}, headers={'ETag': 'abc'}, request=request)

    endpoint = 'https://example.test/resource'
    success_client = httpx.Client(base_url='https://example.test', transport=httpx.MockTransport(success_handler))
    cached = fetch_json(endpoint, cache=cache, budget=budget, client=success_client, ttl_sec=60)
    success_client.close()

    def fail_handler(request: httpx.Request) -> Response:
        raise httpx.ReadTimeout('boom', request=request)

    fail_client = httpx.Client(base_url='https://example.test', transport=httpx.MockTransport(fail_handler))
    try:
        recovered = fetch_json(
            endpoint,
            cache=cache,
            budget=budget,
            client=fail_client,
            ttl_sec=60,
            max_attempts=1,
            base_delay=0.01,
        )
        assert recovered == cached
        snapshot = budget.snapshot()
        assert snapshot.spent == 1
        assert snapshot.skipped == 1
    finally:
        fail_client.close()

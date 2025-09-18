from __future__ import annotations

import hashlib
import json
import logging
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional

import httpx
from tenacity import RetryError, retry, stop_after_attempt, wait_exponential

from ..logging_utils import log_event
from .budget import BudgetManager

LOGGER = logging.getLogger(__name__)
BUDGET_LOGGER = logging.getLogger('budget')


@dataclass
class CacheEntry:
    """Representation of a cached HTTP payload."""

    body: Any
    headers: Dict[str, Any]
    etag: Optional[str]
    last_modified: Optional[str]
    timestamp: float

    def is_expired(self, ttl_sec: int) -> bool:
        if ttl_sec <= 0:
            return False
        return (time.time() - self.timestamp) > ttl_sec


class FileCache:
    """Naive JSON-on-disk cache supporting conditional requests."""

    def __init__(self, cache_dir: Path | str = Path('cache')) -> None:
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        digest = hashlib.sha256(key.encode('utf-8')).hexdigest()
        return self.cache_dir / f'{digest}.json'

    def get(self, key: str, ttl_sec: int) -> Optional[CacheEntry]:
        path = self._path(key)
        if not path.exists():
            return None
        try:
            data = json.loads(path.read_text(encoding='utf-8'))
        except json.JSONDecodeError:
            return None
        entry = CacheEntry(
            body=data.get('body'),
            headers=data.get('headers', {}),
            etag=data.get('etag'),
            last_modified=data.get('last_modified'),
            timestamp=float(data.get('timestamp', 0.0)),
        )
        if entry.is_expired(ttl_sec):
            return None
        return entry

    def set(self, key: str, body: Any, headers: Dict[str, Any]) -> CacheEntry:
        entry = CacheEntry(
            body=body,
            headers=headers,
            etag=headers.get('ETag') or headers.get('etag'),
            last_modified=headers.get('Last-Modified') or headers.get('last-modified'),
            timestamp=time.time(),
        )
        path = self._path(key)
        path.write_text(json.dumps({
            'body': entry.body,
            'headers': entry.headers,
            'etag': entry.etag,
            'last_modified': entry.last_modified,
            'timestamp': entry.timestamp,
        }), encoding='utf-8')
        return entry

    def touch(self, key: str) -> None:
        path = self._path(key)
        if not path.exists():
            return
        try:
            data = json.loads(path.read_text(encoding='utf-8'))
        except json.JSONDecodeError:
            return
        data['timestamp'] = time.time()
        path.write_text(json.dumps(data), encoding='utf-8')


def _default_client(timeout: int, headers: Dict[str, str]) -> httpx.Client:
    return httpx.Client(timeout=timeout, headers=headers)


def fetch_json(
    endpoint: str,
    params: Optional[Dict[str, Any]] = None,
    ttl_sec: int = 0,
    *,
    cache: Optional[FileCache] = None,
    budget: Optional[BudgetManager] = None,
    critical: bool = False,
    timeout: int = 30,
    headers: Optional[Dict[str, str]] = None,
    client: Optional[httpx.Client] = None,
    max_attempts: int = 5,
    base_delay: float = 0.5,
) -> Dict[str, Any]:
    """Fetch JSON data via HTTP with cache-first semantics and budget enforcement."""

    params = params or {}
    cache = cache or FileCache()
    budget = budget or BudgetManager()
    headers = headers or {}
    key = f"{endpoint}|{json.dumps(params, sort_keys=True)}"

    cached = cache.get(key, ttl_sec)
    if cached and not cached.is_expired(ttl_sec):
        log_event(
            LOGGER,
            'cache_hit',
            message='served response from cache',
            endpoint=endpoint,
            remaining_budget=budget.remaining(),
        )
        return cached.body

    if not budget.can_spend(1):
        if cached and not critical:
            log_event(
                LOGGER,
                'budget_degrade',
                level='warning',
                message='budget exhausted, returning stale cache',
                endpoint=endpoint,
                remaining_budget=budget.remaining(),
            )
            log_event(
                BUDGET_LOGGER,
                'budget_degrade',
                level='warning',
                message='budget exhausted, returning stale cache',
                endpoint=endpoint,
                remaining_budget=budget.remaining(),
            )
            budget.mark_skip(1)
            return cached.body
        raise RuntimeError('API budget exhausted')

    effective_headers = dict(headers)
    if cached:
        if cached.etag:
            effective_headers['If-None-Match'] = cached.etag
        if cached.last_modified:
            effective_headers['If-Modified-Since'] = cached.last_modified

    http_client = client or _default_client(timeout, effective_headers)

    @retry(stop=stop_after_attempt(max_attempts), wait=wait_exponential(multiplier=base_delay, min=base_delay))
    def _perform() -> httpx.Response:
        response = http_client.get(endpoint, params=params, headers=effective_headers)
        if response.status_code >= 400:
            response.raise_for_status()
        return response

    try:
        response = _perform()
    except RetryError as exc:  # pragma: no cover - defensive
        if cached and not critical:
            log_event(
                LOGGER,
                'retry_exhausted',
                level='warning',
                message='HTTP retries exhausted, returning cache',
                endpoint=endpoint,
            )
            log_event(
                BUDGET_LOGGER,
                'retry_exhausted',
                level='warning',
                message='HTTP retries exhausted, returning cache',
                endpoint=endpoint,
            )
            budget.mark_skip(1)
            return cached.body
        raise RuntimeError('HTTP request failed') from exc
    except httpx.HTTPStatusError as err:
        if err.response.status_code == 304 and cached:
            cache.touch(key)
            return cached.body
        if cached and not critical:
            log_event(
                LOGGER,
                'http_error_noncritical',
                level='warning',
                message='HTTP error but cache available',
                endpoint=endpoint,
                status_code=err.response.status_code,
            )
            log_event(
                BUDGET_LOGGER,
                'http_error_noncritical',
                level='warning',
                message='HTTP error but cache available',
                endpoint=endpoint,
                status_code=err.response.status_code,
            )
            budget.mark_skip(1)
            return cached.body
        raise

    if response.status_code == 304 and cached:
        cache.touch(key)
        return cached.body

    payload = response.json()
    cache.set(key, payload, dict(response.headers))
    budget.spend(1)
    log_event(
        LOGGER,
        'http_fetch',
        message='fetched from upstream',
        endpoint=endpoint,
        remaining_budget=budget.remaining(),
    )
    log_event(
        BUDGET_LOGGER,
        'budget_spend',
        message='budget token spent',
        endpoint=endpoint,
        remaining_budget=budget.remaining(),
    )
    return payload

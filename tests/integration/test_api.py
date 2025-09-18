
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.db.repo import DatabaseRepo
from app.web.api import app, get_repo


@pytest.fixture
def api_client(tmp_path: Path, monkeypatch) -> TestClient:
    monkeypatch.setenv('DATABASE_URL', f'sqlite:///{tmp_path / "api.db"}')
    monkeypatch.setenv('CACHE_DIR', str(tmp_path / 'cache'))
    monkeypatch.setenv('ADMIN_TOKEN', 'test-token')
    repo = DatabaseRepo()
    repo.apply_migrations()

    def _override_repo() -> DatabaseRepo:
        return repo

    app.dependency_overrides[get_repo] = _override_repo
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


def test_health(api_client: TestClient) -> None:
    response = api_client.get('/healthz')
    assert response.status_code == 200
    assert response.json()['status'] == 'ok'


def test_markets(api_client: TestClient) -> None:
    response = api_client.get('/markets/123')
    assert response.status_code == 200
    body = response.json()
    assert body['fixture_id'] == 123
    assert 'markets' in body


def test_metrics_daily(api_client: TestClient) -> None:
    response = api_client.get('/metrics/daily', params={'date': '2024-01-01'})
    assert response.status_code == 200
    assert response.json()['date'] == '2024-01-01'


def test_bets_daily(api_client: TestClient) -> None:
    response = api_client.get('/bets/daily', params={'date': '2024-01-01'})
    assert response.status_code == 200
    assert response.json()['date'] == '2024-01-01'


def test_jobs_requires_auth(api_client: TestClient) -> None:
    response = api_client.post('/jobs/retrain')
    assert response.status_code == 422
    response = api_client.post('/jobs/retrain', headers={'X-Admin-Token': 'wrong'})
    assert response.status_code == 401


def test_jobs_unknown(api_client: TestClient) -> None:
    response = api_client.post('/jobs/unknown', headers={'X-Admin-Token': 'test-token'})
    assert response.status_code == 404


def test_jobs_success(api_client: TestClient) -> None:
    response = api_client.post('/jobs/retrain', headers={'X-Admin-Token': 'test-token'})
    assert response.status_code == 200
    body = response.json()
    assert body['status'] == 'queued'

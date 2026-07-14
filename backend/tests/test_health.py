from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from app.dependencies import get_database_engine, get_redis_client
from app.main import app


class ConnectionContext:
    async def __aenter__(self) -> AsyncMock:
        connection = AsyncMock()
        connection.execute.return_value = None
        return connection

    async def __aexit__(self, *_args: object) -> None:
        return None


class TimeoutContext:
    def connect(self) -> ConnectionContext:
        return ConnectionContext()


@asynccontextmanager
async def lifespan_stub(_app: object) -> AsyncIterator[None]:
    yield


app.router.lifespan_context = lifespan_stub


def test_liveness() -> None:
    with TestClient(app) as client:
        response = client.get("/api/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "application": "backend"}


def test_readiness_when_dependencies_are_available() -> None:
    redis = AsyncMock()
    redis.ping.return_value = True
    app.dependency_overrides[get_database_engine] = lambda: TimeoutContext()
    app.dependency_overrides[get_redis_client] = lambda: redis
    try:
        with TestClient(app) as client:
            response = client.get("/api/health")
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 200
    assert response.json()["services"] == {
        "postgresql": {"status": "ok", "message": None},
        "redis": {"status": "ok", "message": None},
    }


def test_readiness_returns_503_when_redis_is_unavailable() -> None:
    redis = AsyncMock()
    redis.ping.side_effect = ConnectionError
    app.dependency_overrides[get_database_engine] = lambda: TimeoutContext()
    app.dependency_overrides[get_redis_client] = lambda: redis
    try:
        with TestClient(app) as client:
            response = client.get("/api/health")
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 503
    assert response.json()["detail"]["services"]["redis"]["status"] == "error"

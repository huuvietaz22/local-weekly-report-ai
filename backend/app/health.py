import asyncio

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import text

from app.dependencies import DatabaseEngine, RedisClient
from app.schemas import HealthResponse, ServiceStatus

router = APIRouter(prefix="/api/health", tags=["health"])


@router.get("/live")
async def liveness() -> dict[str, str]:
    return {"status": "ok", "application": "backend"}


async def check_database(engine: DatabaseEngine) -> ServiceStatus:
    try:
        async with asyncio.timeout(3), engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
        return ServiceStatus(status="ok")
    except Exception:
        return ServiceStatus(status="error", message="Không thể kết nối PostgreSQL.")


async def check_redis(redis_client: RedisClient) -> ServiceStatus:
    try:
        async with asyncio.timeout(3):
            await redis_client.ping()
        return ServiceStatus(status="ok")
    except Exception:
        return ServiceStatus(status="error", message="Không thể kết nối Redis.")


@router.get("", response_model=HealthResponse)
async def readiness(
    database_engine: DatabaseEngine,
    redis_client: RedisClient,
) -> HealthResponse:
    database, redis = await asyncio.gather(
        check_database(database_engine), check_redis(redis_client)
    )
    response = HealthResponse(
        status="ok" if database.status == redis.status == "ok" else "error",
        application="backend",
        services={"postgresql": database, "redis": redis},
    )
    if response.status == "error":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=response.model_dump(),
        )
    return response

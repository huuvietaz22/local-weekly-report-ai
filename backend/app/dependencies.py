from collections.abc import AsyncIterator
from typing import Annotated, cast

from fastapi import Depends, Request
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncEngine


def get_database_engine(request: Request) -> AsyncEngine:
    return cast(AsyncEngine, request.app.state.database_engine)


async def get_redis_client(request: Request) -> AsyncIterator[Redis]:
    yield request.app.state.redis_client


DatabaseEngine = Annotated[AsyncEngine, Depends(get_database_engine)]
RedisClient = Annotated[Redis, Depends(get_redis_client)]

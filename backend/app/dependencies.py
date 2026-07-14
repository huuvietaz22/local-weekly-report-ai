from collections.abc import AsyncIterator
from typing import Annotated, cast

from fastapi import Depends, Request
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker


def get_database_engine(request: Request) -> AsyncEngine:
    return cast(AsyncEngine, request.app.state.database_engine)


async def get_redis_client(request: Request) -> AsyncIterator[Redis]:
    yield request.app.state.redis_client


async def get_database_session(request: Request) -> AsyncIterator[AsyncSession]:
    factory = cast(async_sessionmaker[AsyncSession], request.app.state.session_factory)
    async with factory() as session:
        yield session


DatabaseEngine = Annotated[AsyncEngine, Depends(get_database_engine)]
RedisClient = Annotated[Redis, Depends(get_redis_client)]
DatabaseSession = Annotated[AsyncSession, Depends(get_database_session)]

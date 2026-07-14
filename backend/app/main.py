from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.auth_routes import router as auth_router
from app.config import get_settings
from app.department_routes import router as department_router
from app.document_routes import router as document_router
from app.document_type_routes import router as document_type_router
from app.errors import AppError, app_error_handler, validation_error_handler
from app.health import router as health_router
from app.processing_routes import router as processing_router
from app.project_routes import router as project_router
from app.tag_routes import router as tag_router
from app.user_routes import router as user_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    app.state.database_engine = create_async_engine(settings.database_url, pool_pre_ping=True)
    app.state.session_factory = async_sessionmaker(
        app.state.database_engine, expire_on_commit=False
    )
    app.state.redis_client = Redis.from_url(settings.redis_url, decode_responses=True)
    yield
    await app.state.redis_client.aclose()
    await app.state.database_engine.dispose()


settings = get_settings()
app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)
app.add_exception_handler(AppError, app_error_handler)  # type: ignore[arg-type]
app.add_exception_handler(RequestValidationError, validation_error_handler)  # type: ignore[arg-type]
app.add_middleware(
    CORSMiddleware,
    allow_origins=[str(origin).rstrip("/") for origin in settings.backend_cors_origins],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "X-CSRF-Token"],
)
app.include_router(health_router)
app.include_router(auth_router)
app.include_router(user_router)
app.include_router(department_router)
app.include_router(project_router)
app.include_router(tag_router)
app.include_router(document_type_router)
app.include_router(document_router)
app.include_router(processing_router)

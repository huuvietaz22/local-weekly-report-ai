from collections.abc import AsyncIterator

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.dependencies import get_database_session
from app.main import app
from app.models import Permission, Role, User
from app.security import hash_password


@pytest_asyncio.fixture
async def database_factory() -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as database:
        permission_codes = {
            "users:manage",
            "departments.read",
            "departments.create",
            "departments.update",
            "departments.delete",
            "departments.restore",
            "projects.read",
            "projects.create",
            "projects.update",
            "projects.delete",
            "projects.restore",
            "projects.members.manage",
            "tags.read",
            "tags.manage",
            "documents.read",
            "documents.upload",
            "documents.update",
            "documents.delete",
            "documents.restore",
            "documents.download",
            "documents.manage_versions",
            "document_types.read",
            "document_types.manage",
            "document_processing.read",
            "document_processing.run",
            "document_processing.retry",
            "document_processing.cancel",
            "document_content.read",
            "document_content.search",
            "document_content.update",
            "document_content.revisions.read",
            "document_content.revisions.restore",
        }
        permissions = {code: Permission(code=code, description=code) for code in permission_codes}
        admin_role = Role(
            name="Administrator",
            description="Quản trị",
            is_system=True,
            permissions=list(permissions.values()),
        )
        editor_role = Role(
            name="Editor",
            description="Biên tập",
            is_system=True,
            permissions=[
                permissions[code]
                for code in (
                    "departments.read",
                    "projects.read",
                    "projects.create",
                    "projects.update",
                    "projects.members.manage",
                    "tags.read",
                    "documents.read",
                    "documents.upload",
                    "documents.update",
                    "documents.download",
                    "documents.manage_versions",
                    "document_types.read",
                    "document_processing.read",
                    "document_processing.run",
                    "document_content.read",
                    "document_content.search",
                    "document_content.update",
                    "document_content.revisions.read",
                    "document_content.revisions.restore",
                )
            ],
        )
        viewer_role = Role(
            name="Viewer",
            description="Xem",
            is_system=True,
            permissions=[
                permissions[code]
                for code in (
                    "departments.read",
                    "projects.read",
                    "tags.read",
                    "documents.read",
                    "documents.download",
                    "document_types.read",
                    "document_processing.read",
                    "document_content.read",
                    "document_content.search",
                )
            ],
        )
        database.add_all(
            [
                User(
                    username="admin",
                    email="admin@example.com",
                    full_name="Admin Test",
                    password_hash=hash_password("Admin123!Test"),
                    must_change_password=False,
                    roles=[admin_role],
                ),
                User(
                    username="editor",
                    email="editor@example.com",
                    full_name="Editor Test",
                    password_hash=hash_password("Editor123!Test"),
                    must_change_password=False,
                    roles=[editor_role],
                ),
                User(
                    username="viewer",
                    email="viewer@example.com",
                    full_name="Viewer Test",
                    password_hash=hash_password("Viewer123!Test"),
                    must_change_password=False,
                    roles=[viewer_role],
                ),
                User(
                    username="firstlogin",
                    email="first@example.com",
                    full_name="First Login",
                    password_hash=hash_password("Initial123!Test"),
                    must_change_password=True,
                    roles=[viewer_role],
                ),
                User(
                    username="locked",
                    email="locked@example.com",
                    full_name="Locked User",
                    password_hash=hash_password("Locked123!Test"),
                    must_change_password=False,
                    is_locked=True,
                    roles=[viewer_role],
                ),
            ]
        )
        await database.commit()
    yield factory
    await engine.dispose()


@pytest_asyncio.fixture
async def client(
    database_factory: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncClient]:
    async def database_override() -> AsyncIterator[AsyncSession]:
        async with database_factory() as database:
            yield database

    app.dependency_overrides[get_database_session] = database_override
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as test_client:
        yield test_client
    app.dependency_overrides.pop(get_database_session, None)

import uuid
from datetime import UTC, datetime

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy.sql import Select

from app.auth_schemas import RoleResponse, UserResponse
from app.models import AuthSession, Role, User


def utc_now() -> datetime:
    return datetime.now(UTC)


def ensure_aware(value: datetime) -> datetime:
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


def user_query() -> Select[tuple[User]]:
    return select(User).options(selectinload(User.roles).selectinload(Role.permissions))


async def get_user_by_username(session: AsyncSession, username: str) -> User | None:
    result = await session.execute(
        user_query().where(func.lower(User.username) == username.strip().lower())
    )
    return result.scalar_one_or_none()


async def get_user_by_id(session: AsyncSession, user_id: uuid.UUID) -> User | None:
    result = await session.execute(user_query().where(User.id == user_id))
    return result.scalar_one_or_none()


async def get_auth_session(session: AsyncSession, token_hash: str) -> AuthSession | None:
    result = await session.execute(
        select(AuthSession)
        .options(
            selectinload(AuthSession.user).selectinload(User.roles).selectinload(Role.permissions)
        )
        .where(AuthSession.token_hash == token_hash, AuthSession.revoked_at.is_(None))
    )
    return result.scalar_one_or_none()


async def get_roles_by_ids(session: AsyncSession, role_ids: list[uuid.UUID]) -> list[Role]:
    result = await session.execute(
        select(Role).options(selectinload(Role.permissions)).where(Role.id.in_(role_ids))
    )
    return list(result.scalars().unique())


async def list_users(
    session: AsyncSession, page: int, page_size: int, search: str | None
) -> tuple[list[User], int]:
    filters = []
    if search:
        pattern = f"%{search.strip()}%"
        filters.append(
            or_(
                User.username.ilike(pattern),
                User.full_name.ilike(pattern),
                User.email.ilike(pattern),
            )
        )
    count = await session.scalar(select(func.count(User.id)).where(*filters))
    result = await session.execute(
        user_query()
        .where(*filters)
        .order_by(User.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(result.scalars().unique()), count or 0


def has_permission(user: User, permission_code: str) -> bool:
    return any(
        permission.code == permission_code for role in user.roles for permission in role.permissions
    )


def to_user_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        is_active=user.is_active,
        is_locked=user.is_locked,
        must_change_password=user.must_change_password,
        locked_until=user.locked_until,
        roles=[
            RoleResponse(
                id=role.id,
                name=role.name,
                description=role.description,
                permissions=sorted(permission.code for permission in role.permissions),
            )
            for role in sorted(user.roles, key=lambda item: item.name)
        ],
        created_at=user.created_at,
        updated_at=user.updated_at,
        version=user.version,
    )

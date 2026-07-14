import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from app.auth_dependencies import CsrfSession, require_permission
from app.auth_schemas import (
    RoleResponse,
    UserCreateRequest,
    UserResponse,
    UsersPageResponse,
    UserUpdateRequest,
)
from app.auth_service import (
    get_roles_by_ids,
    get_user_by_id,
    list_users,
    to_user_response,
)
from app.dependencies import DatabaseSession
from app.domain_schemas import UserSummary
from app.domain_service import user_summary
from app.errors import AppError
from app.models import Role, User
from app.security import hash_password

router = APIRouter(prefix="/api", tags=["user-management"])
Administrator = Annotated[User, Depends(require_permission("users:manage"))]


async def require_user(database: DatabaseSession, user_id: uuid.UUID) -> User:
    user = await get_user_by_id(database, user_id)
    if user is None:
        raise AppError(status.HTTP_404_NOT_FOUND, "USER_NOT_FOUND", "Không tìm thấy người dùng.")
    return user


@router.get("/roles", response_model=list[RoleResponse])
async def get_roles(_administrator: Administrator, database: DatabaseSession) -> list[RoleResponse]:
    result = await database.execute(
        select(Role).options(selectinload(Role.permissions)).order_by(Role.name)
    )
    return [
        RoleResponse(
            id=role.id,
            name=role.name,
            description=role.description,
            permissions=sorted(permission.code for permission in role.permissions),
        )
        for role in result.scalars().unique()
    ]


@router.get("/users", response_model=UsersPageResponse)
async def get_users(
    _administrator: Administrator,
    database: DatabaseSession,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    search: Annotated[str | None, Query(max_length=100)] = None,
) -> UsersPageResponse:
    users, total = await list_users(database, page, page_size, search)
    return UsersPageResponse(
        items=[to_user_response(user) for user in users],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/users/directory", response_model=list[UserSummary])
async def get_user_directory(
    _reader: Annotated[User, Depends(require_permission("projects.read"))],
    database: DatabaseSession,
    search: Annotated[str | None, Query(max_length=100)] = None,
) -> list[UserSummary]:
    query = select(User).where(User.is_active.is_(True), User.is_locked.is_(False))
    if search:
        pattern = f"%{search.strip()}%"
        query = query.where(User.full_name.ilike(pattern) | User.username.ilike(pattern))
    users = (await database.scalars(query.order_by(User.full_name).limit(50))).all()
    return [user_summary(user) for user in users]


@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    payload: UserCreateRequest,
    _csrf: CsrfSession,
    _administrator: Administrator,
    database: DatabaseSession,
) -> UserResponse:
    roles = await get_roles_by_ids(database, payload.role_ids)
    if len(roles) != len(set(payload.role_ids)):
        raise AppError(
            status.HTTP_400_BAD_REQUEST, "ROLE_NOT_FOUND", "Một hoặc nhiều vai trò không tồn tại."
        )
    user = User(
        username=payload.username.strip().lower(),
        email=str(payload.email).lower() if payload.email else None,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        must_change_password=True,
        roles=roles,
    )
    database.add(user)
    try:
        await database.commit()
    except IntegrityError as error:
        await database.rollback()
        raise AppError(
            status.HTTP_409_CONFLICT,
            "USER_ALREADY_EXISTS",
            "Tên đăng nhập hoặc email đã tồn tại.",
        ) from error
    created = await get_user_by_id(database, user.id)
    assert created is not None
    return to_user_response(created)


@router.patch("/users/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: uuid.UUID,
    payload: UserUpdateRequest,
    _csrf: CsrfSession,
    administrator: Administrator,
    database: DatabaseSession,
) -> UserResponse:
    user = await require_user(database, user_id)
    if user.version != payload.version:
        raise AppError(
            status.HTTP_409_CONFLICT,
            "VERSION_CONFLICT",
            "Dữ liệu người dùng đã thay đổi. Vui lòng tải lại trang.",
        )
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if "email" in payload.model_fields_set:
        user.email = str(payload.email).lower() if payload.email else None
    if payload.is_active is not None:
        if user.id == administrator.id and not payload.is_active:
            raise AppError(
                status.HTTP_400_BAD_REQUEST,
                "SELF_DISABLE_DENIED",
                "Bạn không thể vô hiệu hóa chính mình.",
            )
        user.is_active = payload.is_active
    if payload.role_ids is not None:
        roles = await get_roles_by_ids(database, payload.role_ids)
        if len(roles) != len(set(payload.role_ids)):
            raise AppError(
                status.HTTP_400_BAD_REQUEST,
                "ROLE_NOT_FOUND",
                "Một hoặc nhiều vai trò không tồn tại.",
            )
        if user.id == administrator.id and not any(role.name == "Administrator" for role in roles):
            raise AppError(
                status.HTTP_400_BAD_REQUEST,
                "SELF_ROLE_DENIED",
                "Bạn không thể gỡ vai trò Administrator của chính mình.",
            )
        user.roles = roles
    user.version += 1
    try:
        await database.commit()
    except IntegrityError as error:
        await database.rollback()
        raise AppError(
            status.HTTP_409_CONFLICT, "EMAIL_ALREADY_EXISTS", "Email đã được sử dụng."
        ) from error
    updated = await get_user_by_id(database, user.id)
    assert updated is not None
    return to_user_response(updated)


@router.post("/users/{user_id}/lock", response_model=UserResponse)
async def lock_user(
    user_id: uuid.UUID,
    _csrf: CsrfSession,
    administrator: Administrator,
    database: DatabaseSession,
) -> UserResponse:
    user = await require_user(database, user_id)
    if user.id == administrator.id:
        raise AppError(
            status.HTTP_400_BAD_REQUEST, "SELF_LOCK_DENIED", "Bạn không thể khóa chính mình."
        )
    user.is_locked = True
    user.version += 1
    await database.commit()
    updated = await get_user_by_id(database, user.id)
    assert updated is not None
    return to_user_response(updated)


@router.post("/users/{user_id}/unlock", response_model=UserResponse)
async def unlock_user(
    user_id: uuid.UUID,
    _csrf: CsrfSession,
    _administrator: Administrator,
    database: DatabaseSession,
) -> UserResponse:
    user = await require_user(database, user_id)
    user.is_locked = False
    user.locked_until = None
    user.failed_login_attempts = 0
    user.version += 1
    await database.commit()
    updated = await get_user_by_id(database, user.id)
    assert updated is not None
    return to_user_response(updated)

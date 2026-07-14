from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.auth_dependencies import CsrfSession, CurrentUser
from app.auth_schemas import (
    ChangePasswordRequest,
    LoginRequest,
    LoginResponse,
    MessageResponse,
    UserResponse,
)
from app.auth_service import ensure_aware, get_user_by_username, to_user_response, utc_now
from app.config import Settings, get_settings
from app.dependencies import DatabaseSession
from app.errors import AppError
from app.models import AuthSession
from app.security import (
    DUMMY_PASSWORD_HASH,
    generate_secret,
    hash_password,
    hash_secret,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["authentication"])


@router.post("/login", response_model=LoginResponse)
async def login(
    payload: LoginRequest,
    response: Response,
    database: DatabaseSession,
    settings: Annotated[Settings, Depends(get_settings)],
) -> LoginResponse:
    user = await get_user_by_username(database, payload.username)
    if user is None:
        verify_password(payload.password, DUMMY_PASSWORD_HASH)
        raise AppError(
            status.HTTP_401_UNAUTHORIZED,
            "INVALID_CREDENTIALS",
            "Tên đăng nhập hoặc mật khẩu không đúng.",
        )

    now = utc_now()
    if user.is_locked:
        raise AppError(
            status.HTTP_423_LOCKED, "ACCOUNT_LOCKED", "Tài khoản đã bị khóa bởi quản trị viên."
        )
    if user.locked_until and ensure_aware(user.locked_until) > now:
        raise AppError(
            status.HTTP_423_LOCKED,
            "ACCOUNT_TEMPORARILY_LOCKED",
            "Tài khoản tạm khóa do đăng nhập sai nhiều lần. Vui lòng thử lại sau.",
        )
    if not user.is_active:
        raise AppError(
            status.HTTP_403_FORBIDDEN, "ACCOUNT_INACTIVE", "Tài khoản chưa được kích hoạt."
        )

    if not verify_password(payload.password, user.password_hash):
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= settings.login_max_attempts:
            user.locked_until = now + timedelta(minutes=settings.login_lock_minutes)
            user.failed_login_attempts = 0
        await database.commit()
        raise AppError(
            status.HTTP_401_UNAUTHORIZED,
            "INVALID_CREDENTIALS",
            "Tên đăng nhập hoặc mật khẩu không đúng.",
        )

    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = now
    raw_token = generate_secret()
    csrf_token = generate_secret()
    auth_session = AuthSession(
        user_id=user.id,
        token_hash=hash_secret(raw_token),
        csrf_hash=hash_secret(csrf_token),
        created_at=now,
        expires_at=now + timedelta(minutes=settings.session_ttl_minutes),
    )
    database.add(auth_session)
    await database.commit()
    await database.refresh(user)
    response.set_cookie(
        key=settings.session_cookie_name,
        value=raw_token,
        max_age=settings.session_ttl_minutes * 60,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
        path="/",
    )
    response.set_cookie(
        key=settings.csrf_cookie_name,
        value=csrf_token,
        max_age=settings.session_ttl_minutes * 60,
        httponly=False,
        secure=settings.cookie_secure,
        samesite="strict",
        path="/",
    )
    return LoginResponse(user=to_user_response(user))


@router.post("/logout", response_model=MessageResponse)
async def logout(
    response: Response,
    auth_session: CsrfSession,
    database: DatabaseSession,
    settings: Annotated[Settings, Depends(get_settings)],
) -> MessageResponse:
    auth_session.revoked_at = utc_now()
    await database.commit()
    response.delete_cookie(settings.session_cookie_name, path="/")
    response.delete_cookie(settings.csrf_cookie_name, path="/")
    return MessageResponse(message="Đã đăng xuất.")


@router.get("/me", response_model=UserResponse)
async def current_user(user: CurrentUser) -> UserResponse:
    return to_user_response(user)


@router.post("/change-password", response_model=MessageResponse)
async def change_password(
    payload: ChangePasswordRequest,
    _auth_session: CsrfSession,
    user: CurrentUser,
    database: DatabaseSession,
) -> MessageResponse:
    if not verify_password(payload.current_password, user.password_hash):
        raise AppError(
            status.HTTP_400_BAD_REQUEST, "CURRENT_PASSWORD_INVALID", "Mật khẩu hiện tại không đúng."
        )
    user.password_hash = hash_password(payload.new_password)
    user.must_change_password = False
    user.version += 1
    await database.commit()
    return MessageResponse(message="Đổi mật khẩu thành công.")

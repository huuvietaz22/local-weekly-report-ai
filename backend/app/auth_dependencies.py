from collections.abc import Awaitable, Callable
from typing import Annotated

from fastapi import Depends, Request, status

from app.auth_service import ensure_aware, get_auth_session, has_permission, utc_now
from app.config import Settings, get_settings
from app.dependencies import DatabaseSession
from app.errors import AppError
from app.models import AuthSession, User
from app.security import hash_secret, secrets_match


async def get_current_auth_session(
    request: Request,
    database: DatabaseSession,
    settings: Annotated[Settings, Depends(get_settings)],
) -> AuthSession:
    token = request.cookies.get(settings.session_cookie_name)
    if not token:
        raise AppError(status.HTTP_401_UNAUTHORIZED, "NOT_AUTHENTICATED", "Bạn chưa đăng nhập.")
    auth_session = await get_auth_session(database, hash_secret(token))
    if auth_session is None or ensure_aware(auth_session.expires_at) <= utc_now():
        raise AppError(
            status.HTTP_401_UNAUTHORIZED,
            "SESSION_EXPIRED",
            "Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.",
        )
    if not auth_session.user.is_active or auth_session.user.is_locked:
        raise AppError(status.HTTP_403_FORBIDDEN, "ACCOUNT_LOCKED", "Tài khoản đã bị khóa.")
    return auth_session


async def get_current_user(
    auth_session: Annotated[AuthSession, Depends(get_current_auth_session)],
) -> User:
    return auth_session.user


async def verify_csrf(
    request: Request,
    auth_session: Annotated[AuthSession, Depends(get_current_auth_session)],
) -> AuthSession:
    csrf_token = request.headers.get("X-CSRF-Token")
    if not csrf_token or not secrets_match(csrf_token, auth_session.csrf_hash):
        raise AppError(status.HTTP_403_FORBIDDEN, "INVALID_CSRF", "Yêu cầu bảo mật không hợp lệ.")
    return auth_session


def require_permission(permission_code: str) -> Callable[..., Awaitable[User]]:
    async def permission_dependency(
        user: Annotated[User, Depends(get_current_user)],
    ) -> User:
        if user.must_change_password:
            raise AppError(
                status.HTTP_403_FORBIDDEN,
                "PASSWORD_CHANGE_REQUIRED",
                "Bạn phải đổi mật khẩu trước khi tiếp tục.",
            )
        if not has_permission(user, permission_code):
            raise AppError(
                status.HTTP_403_FORBIDDEN,
                "PERMISSION_DENIED",
                "Bạn không có quyền thực hiện thao tác này.",
            )
        return user

    return permission_dependency


CurrentUser = Annotated[User, Depends(get_current_user)]
CsrfSession = Annotated[AuthSession, Depends(verify_csrf)]

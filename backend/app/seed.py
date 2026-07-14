import asyncio

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import selectinload

from app.config import get_settings
from app.models import Permission, Role, User
from app.security import hash_password

PERMISSIONS = {
    "users:manage": "Quản lý tài khoản và phân quyền.",
    "documents:read": "Xem tài liệu được cấp quyền.",
    "documents:write": "Tạo và cập nhật tài liệu.",
    "timeline:read": "Xem timeline.",
    "timeline:write": "Tạo và cập nhật timeline.",
    "reports:read": "Xem và tải báo cáo.",
    "reports:write": "Tạo, chỉnh sửa và xuất báo cáo.",
}

ROLE_PERMISSIONS = {
    "Administrator": set(PERMISSIONS),
    "Editor": {
        "documents:read",
        "documents:write",
        "timeline:read",
        "timeline:write",
        "reports:read",
        "reports:write",
    },
    "Viewer": {"documents:read", "timeline:read", "reports:read"},
}

ROLE_DESCRIPTIONS = {
    "Administrator": "Quản trị toàn bộ hệ thống.",
    "Editor": "Quản lý tài liệu, timeline và báo cáo.",
    "Viewer": "Chỉ xem dữ liệu được cấp quyền.",
}


async def seed() -> None:
    settings = get_settings()
    if settings.app_env != "development":
        raise RuntimeError("Seed tài khoản mặc định chỉ được phép trong môi trường development.")
    engine = create_async_engine(settings.database_url)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as database:
        existing_permissions = {
            item.code: item for item in (await database.scalars(select(Permission))).all()
        }
        for code, description in PERMISSIONS.items():
            if code not in existing_permissions:
                permission = Permission(code=code, description=description)
                database.add(permission)
                existing_permissions[code] = permission

        existing_roles = {
            item.name: item
            for item in (
                await database.scalars(select(Role).options(selectinload(Role.permissions)))
            ).unique()
        }
        for name, permission_codes in ROLE_PERMISSIONS.items():
            role = existing_roles.get(name)
            if role is None:
                role = Role(name=name, description=ROLE_DESCRIPTIONS[name], is_system=True)
                database.add(role)
                existing_roles[name] = role
            role.permissions = [existing_permissions[code] for code in sorted(permission_codes)]
        await database.flush()

        admin = await database.scalar(
            select(User)
            .options(selectinload(User.roles))
            .where(User.username == settings.development_admin_username.lower())
        )
        if admin is None:
            admin = User(
                username=settings.development_admin_username.lower(),
                email=settings.development_admin_email.lower(),
                full_name="Quản trị viên phát triển",
                password_hash=hash_password(settings.development_admin_password),
                must_change_password=True,
                roles=[existing_roles["Administrator"]],
            )
            database.add(admin)
        await database.commit()
    await engine.dispose()


def main() -> None:
    asyncio.run(seed())


if __name__ == "__main__":
    main()

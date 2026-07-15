import asyncio
from datetime import UTC, date, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import selectinload

from app.config import get_settings
from app.models import Department, DocumentType, Permission, Project, ProjectMember, Role, Tag, User
from app.security import hash_password

PERMISSIONS = {
    "users:manage": "Quản lý tài khoản và phân quyền.",
    "documents:read": "Xem tài liệu được cấp quyền.",
    "documents:write": "Tạo và cập nhật tài liệu.",
    "timeline:read": "Xem timeline.",
    "timeline:write": "Tạo và cập nhật timeline.",
    "reports:read": "Xem và tải báo cáo.",
    "reports:write": "Tạo, chỉnh sửa và xuất báo cáo.",
    "departments.read": "Xem phòng ban.",
    "departments.create": "Tạo phòng ban.",
    "departments.update": "Cập nhật phòng ban.",
    "departments.delete": "Xóa mềm phòng ban.",
    "departments.restore": "Khôi phục phòng ban.",
    "projects.read": "Xem dự án được cấp quyền.",
    "projects.create": "Tạo dự án.",
    "projects.update": "Cập nhật dự án được quản lý.",
    "projects.delete": "Xóa mềm dự án.",
    "projects.restore": "Khôi phục dự án.",
    "projects.members.manage": "Quản lý thành viên dự án.",
    "tags.read": "Xem tags.",
    "tags.manage": "Quản lý tags.",
    "documents.read": "Xem tai lieu duoc cap quyen.",
    "documents.upload": "Tai tai lieu len.",
    "documents.update": "Cap nhat metadata tai lieu.",
    "documents.delete": "Xoa mem tai lieu.",
    "documents.restore": "Khoi phuc tai lieu.",
    "documents.download": "Tai xuong va xem truoc tai lieu.",
    "documents.manage_versions": "Quan ly phien ban tai lieu.",
    "document_types.read": "Xem loai tai lieu.",
    "document_types.manage": "Quan ly loai tai lieu.",
    "document_processing.read": "Xem ket qua xu ly tai lieu.",
    "document_processing.run": "Khoi dong va xu ly lai tai lieu.",
    "document_processing.retry": "Thu lai xu ly tai lieu.",
    "document_processing.cancel": "Huy tac vu xu ly tai lieu.",
    "document_content.read": "Xem noi dung trich xuat.",
    "document_content.search": "Tim kiem trong noi dung tai lieu.",
    "document_content.update": "Chinh sua noi dung trich xuat.",
    "document_content.revisions.read": "Xem lich su chinh sua noi dung.",
    "document_content.revisions.restore": "Khoi phuc noi dung da chinh sua.",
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
        "document_processing.retry",
        "document_processing.cancel",
        "document_content.read",
        "document_content.search",
        "document_content.update",
        "document_content.revisions.read",
        "document_content.revisions.restore",
    },
    "Viewer": {
        "documents:read",
        "timeline:read",
        "reports:read",
        "departments.read",
        "projects.read",
        "tags.read",
        "documents.read",
        "documents.download",
        "document_types.read",
        "document_processing.read",
        "document_content.read",
        "document_content.search",
    },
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
        users = {admin.username: admin}
        for username, full_name, role_name, password in (
            ("editor", "Biên tập viên phát triển", "Editor", "Editor123!ChangeMe"),
            ("viewer", "Người xem phát triển", "Viewer", "Viewer123!ChangeMe"),
        ):
            user = await database.scalar(
                select(User).options(selectinload(User.roles)).where(User.username == username)
            )
            if user is None:
                user = User(
                    username=username,
                    email=f"{username}@example.com",
                    full_name=full_name,
                    password_hash=hash_password(password),
                    must_change_password=True,
                    roles=[existing_roles[role_name]],
                )
                database.add(user)
            users[username] = user
        await database.flush()

        departments: dict[str, Department] = {}
        for code, name, manager in (
            ("CNTT", "Phòng Công nghệ thông tin", admin),
            ("KH", "Phòng Kế hoạch", users["editor"]),
        ):
            department = await database.scalar(select(Department).where(Department.code == code))
            if department is None:
                department = Department(
                    code=code,
                    name=name,
                    description="Dữ liệu development.",
                    manager_id=manager.id,
                    is_active=True,
                    members=[manager],
                    created_by=admin.id,
                    updated_by=admin.id,
                )
                database.add(department)
            departments[code] = department
        await database.flush()
        tags: dict[str, Tag] = {}
        for name, slug, color in (
            ("Ưu tiên", "uu-tien", "#DC2626"),
            ("Nội bộ", "noi-bo", "#2563EB"),
            ("Báo cáo", "bao-cao", "#16A34A"),
            ("Cải tiến", "cai-tien", "#9333EA"),
        ):
            tag = await database.scalar(select(Tag).where(Tag.slug == slug))
            if tag is None:
                tag = Tag(
                    name=name,
                    slug=slug,
                    color=color,
                    is_active=True,
                    created_by=admin.id,
                    updated_by=admin.id,
                )
                database.add(tag)
            tags[slug] = tag
        await database.flush()
        for code, name, department_code, owner, progress, tag_slugs in (
            ("WR-AI", "Local Weekly Report AI", "CNTT", admin, 35, ["noi-bo", "cai-tien"]),
            (
                "BC-2026",
                "Chuẩn hóa báo cáo năm 2026",
                "KH",
                users["editor"],
                20,
                ["bao-cao", "uu-tien"],
            ),
        ):
            project = await database.scalar(
                select(Project)
                .options(selectinload(Project.members), selectinload(Project.tags))
                .where(Project.code == code)
            )
            if project is None:
                project = Project(
                    code=code,
                    name=name,
                    description="Dự án development.",
                    department_id=departments[department_code].id,
                    owner_id=owner.id,
                    start_date=date(2026, 7, 1),
                    end_date=date(2026, 12, 31),
                    priority="high",
                    status="active",
                    progress=progress,
                    is_active=True,
                    created_by=admin.id,
                    updated_by=admin.id,
                    tags=[tags[item] for item in tag_slugs],
                )
                database.add(project)
                await database.flush()
            existing_ids = set(
                (
                    await database.scalars(
                        select(ProjectMember.user_id).where(ProjectMember.project_id == project.id)
                    )
                ).all()
            )
            desired_members = {
                users["editor"].id: (users["editor"], "member"),
                users["viewer"].id: (users["viewer"], "viewer"),
                owner.id: (owner, "manager"),
            }
            for member_user, member_role in desired_members.values():
                if member_user.id not in existing_ids:
                    database.add(
                        ProjectMember(
                            project_id=project.id,
                            user_id=member_user.id,
                            project_role=member_role,
                            joined_at=datetime.now(UTC),
                            is_active=True,
                            created_at=datetime.now(UTC),
                            created_by=admin.id,
                        )
                    )
        for code, name in (
            ("REPORT", "Báo cáo"),
            ("PLAN", "Kế hoạch"),
            ("MINUTES", "Biên bản"),
            ("DECISION", "Quyết định"),
            ("OFFICIAL", "Công văn"),
            ("TECHNICAL", "Tài liệu kỹ thuật"),
        ):
            if not await database.scalar(select(DocumentType.id).where(DocumentType.code == code)):
                database.add(
                    DocumentType(code=code, name=name, is_active=True, created_by=admin.id)
                )
        await database.commit()
    await engine.dispose()


def main() -> None:
    asyncio.run(seed())


if __name__ == "__main__":
    main()

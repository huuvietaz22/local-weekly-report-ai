import math
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy.sql import Select

from app.domain_schemas import (
    DepartmentResponse,
    PageMeta,
    ProjectMemberResponse,
    ProjectResponse,
    TagResponse,
    UserSummary,
)
from app.models import Department, Project, ProjectMember, Tag, User


def page_meta(total: int, page: int, page_size: int) -> PageMeta:
    return PageMeta(
        total=total,
        page=page,
        page_size=page_size,
        pages=math.ceil(total / page_size) if total else 0,
    )


def user_summary(user: User) -> UserSummary:
    return UserSummary(
        id=user.id, username=user.username, full_name=user.full_name, email=user.email
    )


def tag_response(tag: Tag) -> TagResponse:
    return TagResponse(
        id=tag.id,
        name=tag.name,
        slug=tag.slug,
        description=tag.description,
        color=tag.color,
        is_active=tag.is_active,
        deleted_at=tag.deleted_at,
        created_at=tag.created_at,
        updated_at=tag.updated_at,
    )


def department_response(department: Department, project_count: int = 0) -> DepartmentResponse:
    return DepartmentResponse(
        id=department.id,
        code=department.code,
        name=department.name,
        description=department.description,
        parent_id=department.parent_id,
        manager_id=department.manager_id,
        email=department.email,
        phone=department.phone,
        address=department.address,
        is_active=department.is_active,
        manager=user_summary(department.manager) if department.manager else None,
        member_count=len(department.members),
        project_count=project_count,
        deleted_at=department.deleted_at,
        created_at=department.created_at,
        updated_at=department.updated_at,
    )


def project_member_response(member: ProjectMember) -> ProjectMemberResponse:
    return ProjectMemberResponse(
        id=member.id,
        user=user_summary(member.user),
        project_role=member.project_role,
        joined_at=member.joined_at,
        left_at=member.left_at,
        is_active=member.is_active,
    )


def project_response(project: Project) -> ProjectResponse:
    active_members = [member for member in project.members if member.is_active]
    return ProjectResponse(
        id=project.id,
        code=project.code,
        name=project.name,
        description=project.description,
        department_id=project.department_id,
        owner_id=project.owner_id,
        start_date=project.start_date,
        end_date=project.end_date,
        actual_end_date=project.actual_end_date,
        priority=project.priority,
        status=project.status,
        progress=project.progress,
        budget=project.budget,
        is_active=project.is_active,
        department=department_response(project.department),
        owner=user_summary(project.owner),
        members=[project_member_response(item) for item in project.members],
        tags=[tag_response(tag) for tag in project.tags],
        member_count=len(active_members),
        deleted_at=project.deleted_at,
        created_at=project.created_at,
        updated_at=project.updated_at,
    )


def department_query() -> Select[tuple[Department]]:
    return select(Department).options(
        selectinload(Department.manager), selectinload(Department.members)
    )


def project_query() -> Select[tuple[Project]]:
    return select(Project).options(
        selectinload(Project.department).selectinload(Department.manager),
        selectinload(Project.department).selectinload(Department.members),
        selectinload(Project.owner),
        selectinload(Project.members).selectinload(ProjectMember.user),
        selectinload(Project.tags),
    )


async def load_department(database: AsyncSession, department_id: uuid.UUID) -> Department | None:
    return (
        await database.execute(department_query().where(Department.id == department_id))
    ).scalar_one_or_none()


async def load_project(database: AsyncSession, project_id: uuid.UUID) -> Project | None:
    return (
        await database.execute(project_query().where(Project.id == project_id))
    ).scalar_one_or_none()


async def load_active_user(database: AsyncSession, user_id: uuid.UUID) -> User | None:
    result = await database.execute(
        select(User).where(User.id == user_id, User.is_active.is_(True), User.is_locked.is_(False))
    )
    return result.scalar_one_or_none()


async def load_tags(database: AsyncSession, tag_ids: list[uuid.UUID]) -> list[Tag]:
    return list(
        (
            await database.scalars(
                select(Tag).where(
                    Tag.id.in_(tag_ids), Tag.deleted_at.is_(None), Tag.is_active.is_(True)
                )
            )
        ).all()
    )


def is_administrator(user: User) -> bool:
    return any(role.name == "Administrator" for role in user.roles)


def is_project_member(project: Project, user: User) -> bool:
    return any(member.user_id == user.id and member.is_active for member in project.members)


def can_manage_project(project: Project, user: User) -> bool:
    return (
        is_administrator(user)
        or project.owner_id == user.id
        or any(
            member.user_id == user.id
            and member.is_active
            and member.project_role in {"manager", "coordinator"}
            for member in project.members
        )
    )

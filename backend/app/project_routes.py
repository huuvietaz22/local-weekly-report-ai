import uuid
from datetime import UTC, date, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError

from app.auth_dependencies import CsrfSession, require_permission
from app.dependencies import DatabaseSession
from app.domain_schemas import (
    ProjectCreate,
    ProjectMemberCreate,
    ProjectMemberResponse,
    ProjectMemberUpdate,
    ProjectPage,
    ProjectResponse,
    ProjectUpdate,
    TagAssignment,
)
from app.domain_service import (
    can_manage_project,
    is_administrator,
    is_project_member,
    load_active_user,
    load_department,
    load_project,
    load_tags,
    page_meta,
    project_member_response,
    project_query,
    project_response,
)
from app.errors import AppError
from app.models import Project, ProjectMember, User

router = APIRouter(prefix="/api/projects", tags=["projects"])
Reader = Annotated[User, Depends(require_permission("projects.read"))]
Creator = Annotated[User, Depends(require_permission("projects.create"))]


async def require_project(
    database: DatabaseSession, project_id: uuid.UUID, user: User, include_deleted: bool = False
) -> Project:
    item = await load_project(database, project_id)
    if item is None or (item.deleted_at and not include_deleted):
        raise AppError(404, "PROJECT_NOT_FOUND", "Không tìm thấy dự án.")
    if not is_administrator(user) and not is_project_member(item, user):
        raise AppError(403, "PROJECT_ACCESS_DENIED", "Bạn không được cấp quyền truy cập dự án này.")
    return item


def ensure_manage(item: Project, user: User) -> None:
    if not can_manage_project(item, user):
        raise AppError(403, "PROJECT_MANAGE_DENIED", "Bạn không có quyền quản lý dự án này.")


async def validate_project_refs(
    database: DatabaseSession, department_id: uuid.UUID, owner_id: uuid.UUID
) -> tuple[object, User]:
    department = await load_department(database, department_id)
    if department is None or department.deleted_at or not department.is_active:
        raise AppError(
            400, "DEPARTMENT_INACTIVE", "Phòng ban không tồn tại hoặc đã ngừng hoạt động."
        )
    owner = await load_active_user(database, owner_id)
    if owner is None:
        raise AppError(400, "OWNER_NOT_FOUND", "Người quản lý phải là người dùng đang hoạt động.")
    return department, owner


def validate_dates(
    start_date: date, end_date: date | None, status_value: str, progress: int
) -> None:
    if end_date and start_date > end_date:
        raise AppError(422, "INVALID_DATE_RANGE", "Ngày bắt đầu không được sau ngày kết thúc.")
    if status_value == "completed" and progress != 100:
        raise AppError(422, "INVALID_COMPLETED_PROGRESS", "Dự án hoàn thành phải có tiến độ 100%.")


@router.get("", response_model=ProjectPage)
async def list_projects(
    reader: Reader,
    database: DatabaseSession,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    search: Annotated[str | None, Query(max_length=100)] = None,
    department_id: uuid.UUID | None = None,
    owner_id: uuid.UUID | None = None,
    status_filter: Annotated[str | None, Query(alias="status")] = None,
    priority: str | None = None,
    member_id: uuid.UUID | None = None,
    start_from: date | None = None,
    end_to: date | None = None,
    include_deleted: bool = False,
    sort_by: Literal[
        "code", "name", "start_date", "end_date", "progress", "created_at"
    ] = "created_at",
    sort_order: Literal["asc", "desc"] = "desc",
) -> ProjectPage:
    filters = []
    if search:
        filters.append(
            or_(
                Project.code.ilike(f"%{search.strip()}%"), Project.name.ilike(f"%{search.strip()}%")
            )
        )
    if department_id:
        filters.append(Project.department_id == department_id)
    if owner_id:
        filters.append(Project.owner_id == owner_id)
    if status_filter:
        filters.append(Project.status == status_filter)
    if priority:
        filters.append(Project.priority == priority)
    if start_from:
        filters.append(Project.start_date >= start_from)
    if end_to:
        filters.append(Project.end_date <= end_to)
    if member_id:
        filters.append(Project.members.any(user_id=member_id, is_active=True))
    if not include_deleted:
        filters.append(Project.deleted_at.is_(None))
    if not is_administrator(reader):
        filters.append(Project.members.any(user_id=reader.id, is_active=True))
    total = await database.scalar(select(func.count(Project.id)).where(*filters)) or 0
    order = getattr(Project, sort_by)
    order = order.desc() if sort_order == "desc" else order.asc()
    items = list(
        (
            await database.execute(
                project_query()
                .where(*filters)
                .order_by(order)
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
        )
        .scalars()
        .unique()
    )
    return ProjectPage(
        items=[project_response(item) for item in items], meta=page_meta(total, page, page_size)
    )


@router.post("", response_model=ProjectResponse, status_code=201)
async def create_project(
    payload: ProjectCreate, _csrf: CsrfSession, actor: Creator, database: DatabaseSession
) -> ProjectResponse:
    _, owner = await validate_project_refs(database, payload.department_id, payload.owner_id)
    tags = await load_tags(database, payload.tag_ids)
    if len(tags) != len(set(payload.tag_ids)):
        raise AppError(400, "TAG_NOT_FOUND", "Một hoặc nhiều tag không hợp lệ.")
    data = payload.model_dump(exclude={"tag_ids"})
    item = Project(**data, tags=tags, created_by=actor.id, updated_by=actor.id)
    item.members.append(
        ProjectMember(
            user=owner,
            user_id=owner.id,
            project_role="manager",
            joined_at=datetime.now(UTC),
            is_active=True,
            created_at=datetime.now(UTC),
            created_by=actor.id,
        )
    )
    database.add(item)
    try:
        await database.commit()
    except IntegrityError as error:
        await database.rollback()
        raise AppError(409, "PROJECT_CODE_EXISTS", "Mã dự án đã tồn tại.") from error
    return project_response((await load_project(database, item.id)) or item)


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: uuid.UUID, reader: Reader, database: DatabaseSession
) -> ProjectResponse:
    return project_response(await require_project(database, project_id, reader))


@router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: uuid.UUID,
    payload: ProjectUpdate,
    _csrf: CsrfSession,
    actor: Reader,
    database: DatabaseSession,
) -> ProjectResponse:
    item = await require_project(database, project_id, actor)
    ensure_manage(item, actor)
    department_id = payload.department_id or item.department_id
    owner_id = payload.owner_id or item.owner_id
    _, owner = await validate_project_refs(database, department_id, owner_id)
    start = payload.start_date or item.start_date
    end = payload.end_date if "end_date" in payload.model_fields_set else item.end_date
    status_value = payload.status or item.status
    progress = payload.progress if payload.progress is not None else item.progress
    validate_dates(start, end, status_value, progress)
    for field in payload.model_fields_set:
        setattr(item, field, getattr(payload, field))
    if owner_id != item.owner_id or not any(
        m.user_id == owner_id and m.is_active and m.project_role == "manager" for m in item.members
    ):
        member = next((m for m in item.members if m.user_id == owner_id), None)
        if member:
            member.is_active = True
            member.left_at = None
            member.project_role = "manager"
        else:
            item.members.append(
                ProjectMember(
                    user_id=owner.id,
                    project_role="manager",
                    joined_at=datetime.now(UTC),
                    is_active=True,
                    created_at=datetime.now(UTC),
                    created_by=actor.id,
                )
            )
    item.updated_by = actor.id
    await database.commit()
    return project_response((await load_project(database, item.id)) or item)


@router.delete("/{project_id}", status_code=204)
async def delete_project(
    project_id: uuid.UUID, _csrf: CsrfSession, actor: Reader, database: DatabaseSession
) -> None:
    item = await require_project(database, project_id, actor)
    if not is_administrator(actor):
        raise AppError(403, "PERMISSION_DENIED", "Chỉ Administrator được xóa dự án.")
    item.deleted_at = datetime.now(UTC)
    item.is_active = False
    item.updated_by = actor.id
    await database.commit()


@router.post("/{project_id}/restore", response_model=ProjectResponse)
async def restore_project(
    project_id: uuid.UUID, _csrf: CsrfSession, actor: Reader, database: DatabaseSession
) -> ProjectResponse:
    if not is_administrator(actor):
        raise AppError(403, "PERMISSION_DENIED", "Chỉ Administrator được khôi phục dự án.")
    item = await require_project(database, project_id, actor, True)
    item.deleted_at = None
    item.is_active = True
    item.updated_by = actor.id
    await database.commit()
    return project_response((await load_project(database, item.id)) or item)


@router.get("/{project_id}/members", response_model=list[ProjectMemberResponse])
async def list_members(
    project_id: uuid.UUID, reader: Reader, database: DatabaseSession
) -> list[ProjectMemberResponse]:
    item = await require_project(database, project_id, reader)
    return [project_member_response(member) for member in item.members]


@router.post("/{project_id}/members", response_model=ProjectMemberResponse, status_code=201)
async def add_member(
    project_id: uuid.UUID,
    payload: ProjectMemberCreate,
    _csrf: CsrfSession,
    actor: Reader,
    database: DatabaseSession,
) -> ProjectMemberResponse:
    item = await require_project(database, project_id, actor)
    ensure_manage(item, actor)
    user = await load_active_user(database, payload.user_id)
    if user is None:
        raise AppError(400, "MEMBER_NOT_FOUND", "Người dùng không tồn tại hoặc không hoạt động.")
    existing = next((member for member in item.members if member.user_id == user.id), None)
    if existing and existing.is_active:
        raise AppError(409, "PROJECT_MEMBER_EXISTS", "Người dùng đã là thành viên dự án.")
    if existing:
        existing.is_active = True
        existing.left_at = None
        existing.joined_at = datetime.now(UTC)
        existing.project_role = payload.project_role
        member = existing
    else:
        member = ProjectMember(
            project_id=item.id,
            user=user,
            user_id=user.id,
            project_role=payload.project_role,
            joined_at=datetime.now(UTC),
            is_active=True,
            created_at=datetime.now(UTC),
            created_by=actor.id,
        )
        database.add(member)
    await database.commit()
    return project_member_response(member)


@router.patch("/{project_id}/members/{member_id}", response_model=ProjectMemberResponse)
async def update_member(
    project_id: uuid.UUID,
    member_id: uuid.UUID,
    payload: ProjectMemberUpdate,
    _csrf: CsrfSession,
    actor: Reader,
    database: DatabaseSession,
) -> ProjectMemberResponse:
    item = await require_project(database, project_id, actor)
    ensure_manage(item, actor)
    member = next((m for m in item.members if m.id == member_id), None)
    if member is None:
        raise AppError(404, "PROJECT_MEMBER_NOT_FOUND", "Không tìm thấy thành viên dự án.")
    member.project_role = payload.project_role
    await database.commit()
    return project_member_response(member)


@router.delete("/{project_id}/members/{member_id}", status_code=204)
async def remove_member(
    project_id: uuid.UUID,
    member_id: uuid.UUID,
    _csrf: CsrfSession,
    actor: Reader,
    database: DatabaseSession,
) -> None:
    item = await require_project(database, project_id, actor)
    ensure_manage(item, actor)
    member = next((m for m in item.members if m.id == member_id and m.is_active), None)
    if member is None:
        raise AppError(404, "PROJECT_MEMBER_NOT_FOUND", "Không tìm thấy thành viên dự án.")
    if member.user_id == item.owner_id:
        raise AppError(
            409, "PROJECT_OWNER_REQUIRED", "Hãy chuyển người quản lý trước khi loại thành viên này."
        )
    member.is_active = False
    member.left_at = datetime.now(UTC)
    await database.commit()


@router.post("/{project_id}/members/{member_id}/restore", response_model=ProjectMemberResponse)
async def restore_member(
    project_id: uuid.UUID,
    member_id: uuid.UUID,
    _csrf: CsrfSession,
    actor: Reader,
    database: DatabaseSession,
) -> ProjectMemberResponse:
    item = await require_project(database, project_id, actor)
    ensure_manage(item, actor)
    member = next((m for m in item.members if m.id == member_id), None)
    if member is None:
        raise AppError(404, "PROJECT_MEMBER_NOT_FOUND", "Không tìm thấy thành viên dự án.")
    member.is_active = True
    member.left_at = None
    member.joined_at = datetime.now(UTC)
    await database.commit()
    return project_member_response(member)


@router.post("/{project_id}/tags", response_model=ProjectResponse)
async def assign_tags(
    project_id: uuid.UUID,
    payload: TagAssignment,
    _csrf: CsrfSession,
    actor: Reader,
    database: DatabaseSession,
) -> ProjectResponse:
    item = await require_project(database, project_id, actor)
    ensure_manage(item, actor)
    tags = await load_tags(database, payload.tag_ids)
    if len(tags) != len(set(payload.tag_ids)):
        raise AppError(400, "TAG_NOT_FOUND", "Một hoặc nhiều tag không hợp lệ.")
    known = {tag.id for tag in item.tags}
    item.tags.extend(tag for tag in tags if tag.id not in known)
    item.updated_by = actor.id
    await database.commit()
    return project_response((await load_project(database, item.id)) or item)


@router.delete("/{project_id}/tags/{tag_id}", response_model=ProjectResponse)
async def remove_tag(
    project_id: uuid.UUID,
    tag_id: uuid.UUID,
    _csrf: CsrfSession,
    actor: Reader,
    database: DatabaseSession,
) -> ProjectResponse:
    item = await require_project(database, project_id, actor)
    ensure_manage(item, actor)
    tag = next((tag for tag in item.tags if tag.id == tag_id), None)
    if tag is None:
        raise AppError(404, "TAG_NOT_ASSIGNED", "Tag chưa được gán cho dự án.")
    item.tags.remove(tag)
    item.updated_by = actor.id
    await database.commit()
    return project_response((await load_project(database, item.id)) or item)

import uuid
from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError

from app.auth_dependencies import CsrfSession, require_permission
from app.dependencies import DatabaseSession
from app.domain_schemas import (
    DepartmentCreate,
    DepartmentPage,
    DepartmentResponse,
    DepartmentTreeNode,
    DepartmentUpdate,
    ProjectPage,
    UserSummary,
)
from app.domain_service import (
    department_query,
    department_response,
    load_active_user,
    load_department,
    page_meta,
    project_query,
    project_response,
    user_summary,
)
from app.errors import AppError
from app.models import Department, Project, User

router = APIRouter(prefix="/api/departments", tags=["departments"])
Reader = Annotated[User, Depends(require_permission("departments.read"))]
Creator = Annotated[User, Depends(require_permission("departments.create"))]
Updater = Annotated[User, Depends(require_permission("departments.update"))]
Deleter = Annotated[User, Depends(require_permission("departments.delete"))]
Restorer = Annotated[User, Depends(require_permission("departments.restore"))]


async def require_department(
    database: DatabaseSession, department_id: uuid.UUID, include_deleted: bool = False
) -> Department:
    item = await load_department(database, department_id)
    if item is None or (item.deleted_at and not include_deleted):
        raise AppError(404, "DEPARTMENT_NOT_FOUND", "Không tìm thấy phòng ban.")
    return item


async def validate_relations(
    database: DatabaseSession,
    department_id: uuid.UUID | None,
    parent_id: uuid.UUID | None,
    manager_id: uuid.UUID | None,
) -> tuple[Department | None, User | None]:
    parent = None
    if parent_id:
        if department_id == parent_id:
            raise AppError(400, "INVALID_PARENT", "Phòng ban không thể là cha của chính nó.")
        parent = await require_department(database, parent_id)
        current = parent
        visited: set[uuid.UUID] = set()
        while current.parent_id:
            if current.id in visited or current.parent_id == department_id:
                raise AppError(409, "DEPARTMENT_CYCLE", "Quan hệ phòng ban tạo thành vòng lặp.")
            visited.add(current.id)
            ancestor = await load_department(database, current.parent_id)
            if ancestor is None:
                break
            current = ancestor
    manager = await load_active_user(database, manager_id) if manager_id else None
    if manager_id and manager is None:
        raise AppError(400, "MANAGER_NOT_FOUND", "Trưởng phòng phải là người dùng đang hoạt động.")
    return parent, manager


@router.get("", response_model=DepartmentPage)
async def list_departments(
    _reader: Reader,
    database: DatabaseSession,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    search: Annotated[str | None, Query(max_length=100)] = None,
    is_active: bool | None = None,
    parent_id: uuid.UUID | None = None,
    active_only: bool = False,
    include_deleted: bool = False,
    sort_by: Literal["code", "name", "created_at"] = "name",
    sort_order: Literal["asc", "desc"] = "asc",
) -> DepartmentPage:
    filters = []
    if search:
        filters.append(
            or_(
                Department.code.ilike(f"%{search.strip()}%"),
                Department.name.ilike(f"%{search.strip()}%"),
            )
        )
    if is_active is not None:
        filters.append(Department.is_active == is_active)
    if active_only:
        filters.append(Department.is_active.is_(True))
    if parent_id:
        filters.append(Department.parent_id == parent_id)
    if not include_deleted:
        filters.append(Department.deleted_at.is_(None))
    total = await database.scalar(select(func.count(Department.id)).where(*filters)) or 0
    order = getattr(Department, sort_by)
    order = order.desc() if sort_order == "desc" else order.asc()
    items = list(
        (
            await database.execute(
                department_query()
                .where(*filters)
                .order_by(order)
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
        )
        .scalars()
        .unique()
    )
    count_rows = (
        await database.execute(
            select(Project.department_id, func.count(Project.id))
            .where(Project.deleted_at.is_(None))
            .group_by(Project.department_id)
        )
    ).all()
    counts: dict[uuid.UUID, int] = {department_id: count for department_id, count in count_rows}
    return DepartmentPage(
        items=[department_response(item, counts.get(item.id, 0)) for item in items],
        meta=page_meta(total, page, page_size),
    )


@router.get("/tree", response_model=list[DepartmentTreeNode])
async def department_tree(_reader: Reader, database: DatabaseSession) -> list[DepartmentTreeNode]:
    items = list(
        (
            await database.execute(
                department_query().where(Department.deleted_at.is_(None)).order_by(Department.name)
            )
        )
        .scalars()
        .unique()
    )
    nodes = {
        item.id: DepartmentTreeNode(**department_response(item).model_dump(), children=[])
        for item in items
    }
    roots: list[DepartmentTreeNode] = []
    for item in items:
        if item.parent_id and item.parent_id in nodes:
            nodes[item.parent_id].children.append(nodes[item.id])
        else:
            roots.append(nodes[item.id])
    return roots


@router.post("", response_model=DepartmentResponse, status_code=201)
async def create_department(
    payload: DepartmentCreate, _csrf: CsrfSession, actor: Creator, database: DatabaseSession
) -> DepartmentResponse:
    _, manager = await validate_relations(database, None, payload.parent_id, payload.manager_id)
    members = []
    for user_id in set(payload.member_ids + ([payload.manager_id] if payload.manager_id else [])):
        user = await load_active_user(database, user_id)
        if user is None:
            raise AppError(400, "MEMBER_NOT_FOUND", "Thành viên phòng ban không hợp lệ.")
        members.append(user)
    item = Department(
        **payload.model_dump(exclude={"member_ids", "email"}),
        email=str(payload.email).lower() if payload.email else None,
        manager=manager,
        members=members,
        created_by=actor.id,
        updated_by=actor.id,
    )
    database.add(item)
    try:
        await database.commit()
    except IntegrityError as error:
        await database.rollback()
        raise AppError(409, "DEPARTMENT_CODE_EXISTS", "Mã phòng ban đã tồn tại.") from error
    return department_response((await load_department(database, item.id)) or item)


@router.get("/{department_id}", response_model=DepartmentResponse)
async def get_department(
    department_id: uuid.UUID, _reader: Reader, database: DatabaseSession
) -> DepartmentResponse:
    item = await require_department(database, department_id)
    count = (
        await database.scalar(
            select(func.count(Project.id)).where(
                Project.department_id == item.id, Project.deleted_at.is_(None)
            )
        )
        or 0
    )
    return department_response(item, count)


@router.patch("/{department_id}", response_model=DepartmentResponse)
async def update_department(
    department_id: uuid.UUID,
    payload: DepartmentUpdate,
    _csrf: CsrfSession,
    actor: Updater,
    database: DatabaseSession,
) -> DepartmentResponse:
    item = await require_department(database, department_id)
    parent_id = payload.parent_id if "parent_id" in payload.model_fields_set else item.parent_id
    manager_id = payload.manager_id if "manager_id" in payload.model_fields_set else item.manager_id
    _, manager = await validate_relations(database, item.id, parent_id, manager_id)
    for field in (
        "name",
        "description",
        "parent_id",
        "manager_id",
        "phone",
        "address",
        "is_active",
    ):
        if field in payload.model_fields_set:
            setattr(item, field, getattr(payload, field))
    if "email" in payload.model_fields_set:
        item.email = str(payload.email).lower() if payload.email else None
    if payload.member_ids is not None:
        members = []
        for user_id in set(payload.member_ids + ([manager_id] if manager_id else [])):
            user = await load_active_user(database, user_id)
            if user is None:
                raise AppError(400, "MEMBER_NOT_FOUND", "Thành viên phòng ban không hợp lệ.")
            members.append(user)
        item.members = members
    item.manager = manager
    item.updated_by = actor.id
    await database.commit()
    return department_response((await load_department(database, item.id)) or item)


@router.delete("/{department_id}", status_code=204)
async def delete_department(
    department_id: uuid.UUID, _csrf: CsrfSession, actor: Deleter, database: DatabaseSession
) -> None:
    item = await require_department(database, department_id)
    child = await database.scalar(
        select(Department.id).where(
            Department.parent_id == item.id, Department.deleted_at.is_(None)
        )
    )
    project = await database.scalar(
        select(Project.id).where(Project.department_id == item.id, Project.deleted_at.is_(None))
    )
    if child or project:
        raise AppError(
            409, "DEPARTMENT_IN_USE", "Phòng ban còn đơn vị con hoặc dự án nên chưa thể xóa."
        )
    item.deleted_at = datetime.now(UTC)
    item.is_active = False
    item.updated_by = actor.id
    await database.commit()


@router.post("/{department_id}/restore", response_model=DepartmentResponse)
async def restore_department(
    department_id: uuid.UUID, _csrf: CsrfSession, actor: Restorer, database: DatabaseSession
) -> DepartmentResponse:
    item = await require_department(database, department_id, True)
    item.deleted_at = None
    item.is_active = True
    item.updated_by = actor.id
    await database.commit()
    return department_response((await load_department(database, item.id)) or item)


@router.get("/{department_id}/members", response_model=list[UserSummary])
async def department_members(
    department_id: uuid.UUID, _reader: Reader, database: DatabaseSession
) -> list[UserSummary]:
    item = await require_department(database, department_id)
    return [user_summary(user) for user in item.members]


@router.get("/{department_id}/projects", response_model=ProjectPage)
async def department_projects(
    department_id: uuid.UUID, reader: Reader, database: DatabaseSession
) -> ProjectPage:
    await require_department(database, department_id)
    query = project_query().where(
        Project.department_id == department_id, Project.deleted_at.is_(None)
    )
    if not any(role.name == "Administrator" for role in reader.roles):
        query = query.where(Project.members.any(user_id=reader.id, is_active=True))
    items = list((await database.execute(query.order_by(Project.name))).scalars().unique())
    return ProjectPage(
        items=[project_response(item) for item in items],
        meta=page_meta(len(items), 1, max(len(items), 1)),
    )

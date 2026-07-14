import uuid
from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError

from app.auth_dependencies import CsrfSession, require_permission
from app.dependencies import DatabaseSession
from app.domain_schemas import TagCreate, TagPage, TagResponse, TagUpdate, slugify
from app.domain_service import page_meta, tag_response
from app.errors import AppError
from app.models import Tag, User

router = APIRouter(prefix="/api/tags", tags=["tags"])
Reader = Annotated[User, Depends(require_permission("tags.read"))]
Manager = Annotated[User, Depends(require_permission("tags.manage"))]


async def require_tag(
    database: DatabaseSession, tag_id: uuid.UUID, include_deleted: bool = False
) -> Tag:
    item = await database.get(Tag, tag_id)
    if item is None or (item.deleted_at and not include_deleted):
        raise AppError(404, "TAG_NOT_FOUND", "Không tìm thấy tag.")
    return item


@router.get("", response_model=TagPage)
async def list_tags(
    _reader: Reader,
    database: DatabaseSession,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 50,
    search: Annotated[str | None, Query(max_length=100)] = None,
    is_active: bool | None = None,
    include_deleted: bool = False,
    sort_by: Literal["name", "slug", "created_at"] = "name",
) -> TagPage:
    filters = []
    if search:
        filters.append(
            or_(Tag.name.ilike(f"%{search.strip()}%"), Tag.slug.ilike(f"%{search.strip()}%"))
        )
    if is_active is not None:
        filters.append(Tag.is_active == is_active)
    if not include_deleted:
        filters.append(Tag.deleted_at.is_(None))
    total = await database.scalar(select(func.count(Tag.id)).where(*filters)) or 0
    items = list(
        (
            await database.scalars(
                select(Tag)
                .where(*filters)
                .order_by(getattr(Tag, sort_by))
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
        ).all()
    )
    return TagPage(
        items=[tag_response(item) for item in items], meta=page_meta(total, page, page_size)
    )


@router.post("", response_model=TagResponse, status_code=201)
async def create_tag(
    payload: TagCreate, _csrf: CsrfSession, actor: Manager, database: DatabaseSession
) -> TagResponse:
    item = Tag(
        name=payload.name,
        slug=slugify(payload.slug or payload.name),
        description=payload.description,
        color=payload.color.upper(),
        is_active=payload.is_active,
        created_by=actor.id,
        updated_by=actor.id,
    )
    database.add(item)
    try:
        await database.commit()
    except IntegrityError as error:
        await database.rollback()
        raise AppError(409, "TAG_EXISTS", "Tên hoặc slug của tag đã tồn tại.") from error
    await database.refresh(item)
    return tag_response(item)


@router.get("/{tag_id}", response_model=TagResponse)
async def get_tag(tag_id: uuid.UUID, _reader: Reader, database: DatabaseSession) -> TagResponse:
    return tag_response(await require_tag(database, tag_id))


@router.patch("/{tag_id}", response_model=TagResponse)
async def update_tag(
    tag_id: uuid.UUID,
    payload: TagUpdate,
    _csrf: CsrfSession,
    actor: Manager,
    database: DatabaseSession,
) -> TagResponse:
    item = await require_tag(database, tag_id)
    if payload.name is not None:
        item.name = " ".join(payload.name.split())
    if "slug" in payload.model_fields_set:
        item.slug = slugify(payload.slug or item.name)
    for field in ("description", "is_active"):
        if field in payload.model_fields_set:
            setattr(item, field, getattr(payload, field))
    if payload.color is not None:
        item.color = payload.color.upper()
    item.updated_by = actor.id
    try:
        await database.commit()
    except IntegrityError as error:
        await database.rollback()
        raise AppError(409, "TAG_EXISTS", "Tên hoặc slug của tag đã tồn tại.") from error
    return tag_response(item)


@router.delete("/{tag_id}", status_code=204)
async def delete_tag(
    tag_id: uuid.UUID, _csrf: CsrfSession, actor: Manager, database: DatabaseSession
) -> None:
    item = await require_tag(database, tag_id)
    item.deleted_at = datetime.now(UTC)
    item.is_active = False
    item.updated_by = actor.id
    await database.commit()


@router.post("/{tag_id}/restore", response_model=TagResponse)
async def restore_tag(
    tag_id: uuid.UUID, _csrf: CsrfSession, actor: Manager, database: DatabaseSession
) -> TagResponse:
    item = await require_tag(database, tag_id, True)
    item.deleted_at = None
    item.is_active = True
    item.updated_by = actor.id
    await database.commit()
    return tag_response(item)

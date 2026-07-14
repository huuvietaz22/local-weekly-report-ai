import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError

from app.auth_dependencies import CsrfSession, require_permission
from app.dependencies import DatabaseSession
from app.document_schemas import DocumentTypeCreate, DocumentTypeResponse, DocumentTypeUpdate
from app.domain_service import is_administrator
from app.errors import AppError
from app.models import Document, DocumentType, User

router = APIRouter(prefix="/api/document-types", tags=["document-types"])
Reader = Annotated[User, Depends(require_permission("document_types.read"))]
Manager = Annotated[User, Depends(require_permission("document_types.manage"))]


@router.get("", response_model=list[DocumentTypeResponse])
async def list_document_types(
    reader: Reader,
    database: DatabaseSession,
    search: Annotated[str | None, Query(max_length=100)] = None,
    include_deleted: bool = False,
) -> list[DocumentType]:
    filters = []
    if search:
        filters.append(
            or_(
                DocumentType.code.ilike(f"%{search.strip()}%"),
                DocumentType.name.ilike(f"%{search.strip()}%"),
            )
        )
    if not include_deleted or not is_administrator(reader):
        filters.append(DocumentType.deleted_at.is_(None))
    return list(
        (
            await database.scalars(select(DocumentType).where(*filters).order_by(DocumentType.name))
        ).all()
    )


@router.post("", response_model=DocumentTypeResponse, status_code=201)
async def create_document_type(
    payload: DocumentTypeCreate, _csrf: CsrfSession, actor: Manager, database: DatabaseSession
) -> DocumentType:
    item = DocumentType(
        code=payload.code.upper(),
        name=payload.name.strip(),
        description=payload.description,
        is_active=True,
        created_by=actor.id,
    )
    database.add(item)
    try:
        await database.commit()
    except IntegrityError as error:
        await database.rollback()
        raise AppError(
            409, "DOCUMENT_TYPE_EXISTS", "Mã hoặc tên loại tài liệu đã tồn tại."
        ) from error
    await database.refresh(item)
    return item


@router.patch("/{type_id}", response_model=DocumentTypeResponse)
async def update_document_type(
    type_id: uuid.UUID,
    payload: DocumentTypeUpdate,
    _csrf: CsrfSession,
    _actor: Manager,
    database: DatabaseSession,
) -> DocumentType:
    item = await database.get(DocumentType, type_id)
    if not item or item.deleted_at:
        raise AppError(404, "DOCUMENT_TYPE_NOT_FOUND", "Không tìm thấy loại tài liệu.")
    for field in payload.model_fields_set:
        setattr(item, field, getattr(payload, field))
    try:
        await database.commit()
    except IntegrityError as error:
        await database.rollback()
        raise AppError(409, "DOCUMENT_TYPE_EXISTS", "Tên loại tài liệu đã tồn tại.") from error
    await database.refresh(item)
    return item


@router.delete("/{type_id}", status_code=204)
async def delete_document_type(
    type_id: uuid.UUID, _csrf: CsrfSession, _actor: Manager, database: DatabaseSession
) -> None:
    item = await database.get(DocumentType, type_id)
    if not item or item.deleted_at:
        raise AppError(404, "DOCUMENT_TYPE_NOT_FOUND", "Không tìm thấy loại tài liệu.")
    if await database.scalar(
        select(Document.id)
        .where(Document.document_type_id == type_id, Document.deleted_at.is_(None))
        .limit(1)
    ):
        raise AppError(409, "DOCUMENT_TYPE_IN_USE", "Loại tài liệu đang được sử dụng.")
    item.deleted_at = datetime.now(UTC)
    item.is_active = False
    await database.commit()


@router.post("/{type_id}/restore", response_model=DocumentTypeResponse)
async def restore_document_type(
    type_id: uuid.UUID, _csrf: CsrfSession, actor: Manager, database: DatabaseSession
) -> DocumentType:
    if not is_administrator(actor):
        raise AppError(403, "PERMISSION_DENIED", "Chỉ Administrator được khôi phục loại tài liệu.")
    item = await database.get(DocumentType, type_id)
    if not item:
        raise AppError(404, "DOCUMENT_TYPE_NOT_FOUND", "Không tìm thấy loại tài liệu.")
    item.deleted_at = None
    item.is_active = True
    await database.commit()
    await database.refresh(item)
    return item

import uuid
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError

from app.auth_dependencies import CsrfSession, require_permission
from app.config import Settings, get_settings
from app.dependencies import DatabaseSession
from app.document_schemas import (
    DocumentPage,
    DocumentResponse,
    DocumentUpdate,
    DocumentVersionResponse,
)
from app.document_service import (
    can_manage_document,
    can_read_document,
    document_query,
    document_response,
    load_document,
    version_response,
)
from app.document_storage import LocalDocumentStorage
from app.domain_service import is_administrator, load_department, load_project, load_tags, page_meta
from app.errors import AppError
from app.models import Department, Document, DocumentType, DocumentVersion, Project, User

router = APIRouter(prefix="/api/documents", tags=["documents"])
Reader = Annotated[User, Depends(require_permission("documents.read"))]
Uploader = Annotated[User, Depends(require_permission("documents.upload"))]
Downloader = Annotated[User, Depends(require_permission("documents.download"))]


async def require_document(
    database: DatabaseSession, document_id: uuid.UUID, user: User, include_deleted: bool = False
) -> Document:
    item = await load_document(database, document_id)
    if item is None or (item.deleted_at and not include_deleted):
        raise AppError(404, "DOCUMENT_NOT_FOUND", "Không tìm thấy tài liệu.")
    if not can_read_document(item, user):
        raise AppError(
            403, "DOCUMENT_ACCESS_DENIED", "Bạn không được cấp quyền truy cập tài liệu này."
        )
    return item


async def validate_references(
    database: DatabaseSession,
    document_type_id: uuid.UUID,
    department_id: uuid.UUID | None,
    project_id: uuid.UUID | None,
    actor: User,
) -> tuple[DocumentType, object | None, Project | None]:
    document_type = await database.get(DocumentType, document_type_id)
    if not document_type or document_type.deleted_at or not document_type.is_active:
        raise AppError(400, "DOCUMENT_TYPE_INVALID", "Loại tài liệu không hợp lệ.")
    department = await load_department(database, department_id) if department_id else None
    project = await load_project(database, project_id) if project_id else None
    if department_id and (not department or department.deleted_at or not department.is_active):
        raise AppError(400, "DEPARTMENT_INVALID", "Phòng ban không hợp lệ.")
    if project_id and (not project or project.deleted_at or not project.is_active):
        raise AppError(400, "PROJECT_INVALID", "Dự án không hợp lệ.")
    if project and department_id and project.department_id != department_id:
        raise AppError(422, "PROJECT_DEPARTMENT_MISMATCH", "Dự án không thuộc phòng ban đã chọn.")
    if (
        not is_administrator(actor)
        and project
        and not any(m.user_id == actor.id and m.is_active for m in project.members)
    ):
        raise AppError(403, "PROJECT_ACCESS_DENIED", "Bạn không được upload vào dự án này.")
    if not is_administrator(actor) and not project:
        raise AppError(
            403, "PROJECT_REQUIRED", "Editor phải upload tài liệu vào dự án được phân công."
        )
    return document_type, department, project


async def create_document_with_file(
    database: DatabaseSession,
    settings: Settings,
    actor: User,
    upload: UploadFile,
    title: str,
    document_type_id: uuid.UUID,
    department_id: uuid.UUID | None,
    project_id: uuid.UUID | None,
    document_date: date | None,
    confidentiality_level: str,
    description: str | None,
    source: str | None,
    tag_ids: list[uuid.UUID],
) -> Document:
    if confidentiality_level not in {"public", "internal", "confidential", "restricted"}:
        raise AppError(422, "INVALID_CONFIDENTIALITY", "Mức độ bảo mật không hợp lệ.")
    _, _, project = await validate_references(
        database, document_type_id, department_id, project_id, actor
    )
    tags = await load_tags(database, tag_ids)
    if len(tags) != len(set(tag_ids)):
        raise AppError(400, "TAG_NOT_FOUND", "Một hoặc nhiều tag không hợp lệ.")
    document_id, version_id = uuid.uuid4(), uuid.uuid4()
    storage = LocalDocumentStorage(settings)
    stored = await storage.save(upload, document_id, version_id)
    duplicate = (
        await database.execute(
            select(DocumentVersion).where(DocumentVersion.sha256 == stored.sha256)
        )
    ).scalar_one_or_none()
    if duplicate:
        storage.delete(stored.relative_path)
        raise AppError(
            409,
            "DUPLICATE_DOCUMENT",
            "File đã tồn tại trong hệ thống.",
            {
                "document_id": str(duplicate.document_id),
                "version_id": str(duplicate.id),
                "version_number": duplicate.version_number,
                "sha256": duplicate.sha256,
            },
        )
    now = datetime.now(UTC)
    item = Document(
        id=document_id,
        title=title.strip(),
        description=description,
        document_type_id=document_type_id,
        department_id=department_id or (project.department_id if project else None),
        project_id=project_id,
        owner_id=actor.id,
        uploaded_by=actor.id,
        document_date=document_date,
        source=source,
        confidentiality_level=confidentiality_level,
        status="uploaded",
        is_active=True,
        created_by=actor.id,
        updated_by=actor.id,
        tags=tags,
    )
    version = DocumentVersion(
        id=version_id,
        document_id=document_id,
        version_number=1,
        original_filename=stored.original_filename,
        stored_filename=stored.stored_filename,
        storage_path=stored.relative_path,
        file_extension=stored.extension,
        mime_type=stored.mime_type,
        file_size=stored.size,
        sha256=stored.sha256,
        processing_status="uploaded",
        uploaded_by=actor.id,
        uploaded_at=now,
        created_at=now,
    )
    item.versions.append(version)
    database.add(item)
    try:
        await database.flush()
        item.current_version_id = version.id
        await database.commit()
    except Exception:
        await database.rollback()
        storage.delete(stored.relative_path)
        raise
    return (await load_document(database, item.id)) or item


@router.get("", response_model=DocumentPage)
async def list_documents(
    reader: Reader,
    database: DatabaseSession,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    search: str | None = None,
    department_id: uuid.UUID | None = None,
    project_id: uuid.UUID | None = None,
    document_type_id: uuid.UUID | None = None,
    uploaded_by: uuid.UUID | None = None,
    status_filter: Annotated[str | None, Query(alias="status")] = None,
    confidentiality_level: str | None = None,
    tag_id: uuid.UUID | None = None,
    document_date_from: date | None = None,
    document_date_to: date | None = None,
    uploaded_from: date | None = None,
    uploaded_to: date | None = None,
    include_deleted: bool = False,
    sort_by: Literal["title", "document_date", "created_at", "status"] = "created_at",
    sort_order: Literal["asc", "desc"] = "desc",
) -> DocumentPage:
    filters = []
    if search:
        filters.append(
            or_(
                Document.title.ilike(f"%{search.strip()}%"),
                Document.versions.any(
                    DocumentVersion.original_filename.ilike(f"%{search.strip()}%")
                ),
            )
        )
    if department_id:
        filters.append(Document.department_id == department_id)
    if project_id:
        filters.append(Document.project_id == project_id)
    if document_type_id:
        filters.append(Document.document_type_id == document_type_id)
    if uploaded_by:
        filters.append(Document.uploaded_by == uploaded_by)
    if status_filter:
        filters.append(Document.status == status_filter)
    else:
        filters.append(Document.status != "archived")
    if confidentiality_level:
        filters.append(Document.confidentiality_level == confidentiality_level)
    if tag_id:
        filters.append(Document.tags.any(id=tag_id))
    if document_date_from:
        filters.append(Document.document_date >= document_date_from)
    if document_date_to:
        filters.append(Document.document_date <= document_date_to)
    if uploaded_from:
        filters.append(func.date(Document.created_at) >= uploaded_from)
    if uploaded_to:
        filters.append(func.date(Document.created_at) <= uploaded_to)
    if not include_deleted or not is_administrator(reader):
        filters.append(Document.deleted_at.is_(None))
    if not is_administrator(reader):
        filters.append(
            or_(
                Document.confidentiality_level == "public",
                Document.owner_id == reader.id,
                Document.uploaded_by == reader.id,
                Document.project.has(Project.members.any(user_id=reader.id, is_active=True)),
                Document.department.has(Department.members.any(User.id == reader.id)),
            )
        )
    total = await database.scalar(select(func.count(Document.id)).where(*filters)) or 0
    order = getattr(Document, sort_by)
    order = order.desc() if sort_order == "desc" else order.asc()
    items = list(
        (
            await database.execute(
                document_query()
                .where(*filters)
                .order_by(order)
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
        )
        .scalars()
        .unique()
    )
    visible = [item for item in items if can_read_document(item, reader)]
    return DocumentPage(
        items=[document_response(item, reader) for item in visible],
        meta=page_meta(total, page, page_size),
    )


@router.post("/upload", response_model=DocumentResponse, status_code=201)
async def upload_document(
    _csrf: CsrfSession,
    actor: Uploader,
    database: DatabaseSession,
    settings: Annotated[Settings, Depends(get_settings)],
    file: Annotated[UploadFile, File()],
    title: Annotated[str, Form(min_length=2, max_length=255)],
    document_type_id: Annotated[uuid.UUID, Form()],
    department_id: Annotated[uuid.UUID | None, Form()] = None,
    project_id: Annotated[uuid.UUID | None, Form()] = None,
    document_date: Annotated[date | None, Form()] = None,
    confidentiality_level: Annotated[str, Form()] = "internal",
    description: Annotated[str | None, Form(max_length=5000)] = None,
    source: Annotated[str | None, Form(max_length=255)] = None,
    tag_ids: Annotated[list[uuid.UUID] | None, Form()] = None,
) -> DocumentResponse:
    item = await create_document_with_file(
        database,
        settings,
        actor,
        file,
        title,
        document_type_id,
        department_id,
        project_id,
        document_date,
        confidentiality_level,
        description,
        source,
        tag_ids or [],
    )
    return document_response(item, actor)


@router.post("/upload-multiple", status_code=207)
async def upload_multiple(
    _csrf: CsrfSession,
    actor: Uploader,
    database: DatabaseSession,
    settings: Annotated[Settings, Depends(get_settings)],
    files: Annotated[list[UploadFile], File()],
    title: Annotated[str, Form(min_length=2, max_length=255)],
    document_type_id: Annotated[uuid.UUID, Form()],
    department_id: Annotated[uuid.UUID | None, Form()] = None,
    project_id: Annotated[uuid.UUID | None, Form()] = None,
    confidentiality_level: Annotated[str, Form()] = "internal",
) -> dict[str, object]:
    if len(files) > settings.max_upload_files:
        raise AppError(422, "TOO_MANY_FILES", "Số file vượt quá giới hạn cho phép.")
    results: list[dict[str, object]] = []
    for upload in files:
        try:
            item = await create_document_with_file(
                database,
                settings,
                actor,
                upload,
                title if len(files) == 1 else f"{title} - {Path(upload.filename or '').stem}",
                document_type_id,
                department_id,
                project_id,
                None,
                confidentiality_level,
                None,
                None,
                [],
            )
            results.append(
                {
                    "filename": item.current_version.original_filename
                    if item.current_version
                    else "",
                    "success": True,
                    "document": document_response(item, actor).model_dump(mode="json"),
                }
            )
        except AppError as error:
            results.append(
                {
                    "filename": upload.filename or "",
                    "success": False,
                    "error": {
                        "code": error.code,
                        "message": error.message,
                        "details": error.details,
                    },
                }
            )
    return {"results": results}


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: uuid.UUID, reader: Reader, database: DatabaseSession
) -> DocumentResponse:
    return document_response(await require_document(database, document_id, reader), reader)


@router.patch("/{document_id}", response_model=DocumentResponse)
async def update_document(
    document_id: uuid.UUID,
    payload: DocumentUpdate,
    _csrf: CsrfSession,
    actor: Annotated[User, Depends(require_permission("documents.update"))],
    database: DatabaseSession,
) -> DocumentResponse:
    item = await require_document(database, document_id, actor)
    if not can_manage_document(item, actor):
        raise AppError(403, "DOCUMENT_MANAGE_DENIED", "Bạn không có quyền sửa tài liệu này.")
    if payload.document_type_id or payload.department_id or payload.project_id:
        await validate_references(
            database,
            payload.document_type_id or item.document_type_id,
            payload.department_id
            if "department_id" in payload.model_fields_set
            else item.department_id,
            payload.project_id if "project_id" in payload.model_fields_set else item.project_id,
            actor,
        )
    for field in payload.model_fields_set - {"tag_ids"}:
        setattr(item, field, getattr(payload, field))
    if payload.tag_ids is not None:
        tags = await load_tags(database, payload.tag_ids)
        if len(tags) != len(set(payload.tag_ids)):
            raise AppError(400, "TAG_NOT_FOUND", "Một hoặc nhiều tag không hợp lệ.")
        item.tags = tags
    item.updated_by = actor.id
    await database.commit()
    return document_response((await load_document(database, item.id)) or item, actor)


@router.delete("/{document_id}", status_code=204)
async def delete_document(
    document_id: uuid.UUID,
    _csrf: CsrfSession,
    actor: Annotated[User, Depends(require_permission("documents.delete"))],
    database: DatabaseSession,
) -> None:
    item = await require_document(database, document_id, actor)
    if not can_manage_document(item, actor):
        raise AppError(403, "DOCUMENT_MANAGE_DENIED", "Bạn không có quyền xóa tài liệu này.")
    item.deleted_at = datetime.now(UTC)
    item.is_active = False
    item.updated_by = actor.id
    await database.commit()


@router.post("/{document_id}/restore", response_model=DocumentResponse)
async def restore_document(
    document_id: uuid.UUID,
    _csrf: CsrfSession,
    actor: Annotated[User, Depends(require_permission("documents.restore"))],
    database: DatabaseSession,
) -> DocumentResponse:
    if not is_administrator(actor):
        raise AppError(403, "PERMISSION_DENIED", "Chỉ Administrator được khôi phục tài liệu.")
    item = await require_document(database, document_id, actor, True)
    item.deleted_at = None
    item.is_active = True
    item.updated_by = actor.id
    await database.commit()
    return document_response((await load_document(database, item.id)) or item, actor)


@router.post("/{document_id}/archive", response_model=DocumentResponse)
async def archive_document(
    document_id: uuid.UUID,
    _csrf: CsrfSession,
    actor: Annotated[User, Depends(require_permission("documents.update"))],
    database: DatabaseSession,
) -> DocumentResponse:
    item = await require_document(database, document_id, actor)
    if not can_manage_document(item, actor):
        raise AppError(403, "DOCUMENT_MANAGE_DENIED", "Bạn không có quyền lưu trữ tài liệu này.")
    item.status = "archived"
    item.updated_by = actor.id
    await database.commit()
    return document_response((await load_document(database, item.id)) or item, actor)


@router.post("/{document_id}/unarchive", response_model=DocumentResponse)
async def unarchive_document(
    document_id: uuid.UUID,
    _csrf: CsrfSession,
    actor: Annotated[User, Depends(require_permission("documents.update"))],
    database: DatabaseSession,
) -> DocumentResponse:
    item = await require_document(database, document_id, actor)
    if not can_manage_document(item, actor):
        raise AppError(403, "DOCUMENT_MANAGE_DENIED", "Bạn không có quyền khôi phục lưu trữ.")
    item.status = "uploaded"
    item.updated_by = actor.id
    await database.commit()
    return document_response((await load_document(database, item.id)) or item, actor)


@router.get("/{document_id}/versions", response_model=list[DocumentVersionResponse])
async def list_versions(
    document_id: uuid.UUID, reader: Reader, database: DatabaseSession
) -> list[DocumentVersionResponse]:
    item = await require_document(database, document_id, reader)
    return [
        version_response(v)
        for v in sorted(item.versions, key=lambda x: x.version_number, reverse=True)
    ]


@router.post("/{document_id}/versions", response_model=DocumentVersionResponse, status_code=201)
async def create_version(
    document_id: uuid.UUID,
    _csrf: CsrfSession,
    actor: Annotated[User, Depends(require_permission("documents.manage_versions"))],
    database: DatabaseSession,
    settings: Annotated[Settings, Depends(get_settings)],
    file: Annotated[UploadFile, File()],
) -> DocumentVersionResponse:
    item = await require_document(database, document_id, actor)
    if not can_manage_document(item, actor):
        raise AppError(403, "DOCUMENT_MANAGE_DENIED", "Bạn không có quyền tạo phiên bản.")
    locked = (
        await database.execute(select(Document).where(Document.id == document_id).with_for_update())
    ).scalar_one()
    version_number = (
        await database.scalar(
            select(func.max(DocumentVersion.version_number)).where(
                DocumentVersion.document_id == document_id
            )
        )
        or 0
    ) + 1
    version_id = uuid.uuid4()
    storage = LocalDocumentStorage(settings)
    stored = await storage.save(file, document_id, version_id)
    duplicate = (
        await database.execute(
            select(DocumentVersion).where(DocumentVersion.sha256 == stored.sha256)
        )
    ).scalar_one_or_none()
    if duplicate:
        storage.delete(stored.relative_path)
        await database.rollback()
        raise AppError(
            409,
            "DUPLICATE_DOCUMENT",
            "File đã tồn tại trong hệ thống.",
            {
                "document_id": str(duplicate.document_id),
                "version_id": str(duplicate.id),
                "version_number": duplicate.version_number,
            },
        )
    now = datetime.now(UTC)
    version = DocumentVersion(
        id=version_id,
        document_id=document_id,
        version_number=version_number,
        original_filename=stored.original_filename,
        stored_filename=stored.stored_filename,
        storage_path=stored.relative_path,
        file_extension=stored.extension,
        mime_type=stored.mime_type,
        file_size=stored.size,
        sha256=stored.sha256,
        processing_status="uploaded",
        uploaded_by=actor.id,
        uploaded_at=now,
        created_at=now,
    )
    database.add(version)
    locked.current_version_id = version.id
    locked.status = "uploaded"
    locked.updated_by = actor.id
    try:
        await database.commit()
    except IntegrityError as error:
        await database.rollback()
        storage.delete(stored.relative_path)
        raise AppError(
            409, "VERSION_CONFLICT", "Xung đột số phiên bản, vui lòng thử lại."
        ) from error
    return version_response(version)


async def require_version(
    database: DatabaseSession, document_id: uuid.UUID, version_id: uuid.UUID, user: User
) -> tuple[Document, DocumentVersion]:
    item = await require_document(database, document_id, user)
    version = next((v for v in item.versions if v.id == version_id), None)
    if not version:
        raise AppError(404, "VERSION_NOT_FOUND", "Không tìm thấy phiên bản tài liệu.")
    return item, version


@router.get("/{document_id}/versions/{version_id}", response_model=DocumentVersionResponse)
async def get_version(
    document_id: uuid.UUID, version_id: uuid.UUID, reader: Reader, database: DatabaseSession
) -> DocumentVersionResponse:
    _, version = await require_version(database, document_id, version_id, reader)
    return version_response(version)


def file_response(version: DocumentVersion, settings: Settings, preview: bool) -> FileResponse:
    storage = LocalDocumentStorage(settings)
    path = storage.resolve(version.storage_path)
    if not path.is_file():
        raise AppError(404, "FILE_NOT_FOUND", "File vật lý không còn tồn tại.")
    disposition = "inline" if preview else "attachment"
    safe_ascii = "document." + version.file_extension
    headers = {
        "Content-Disposition": (
            f'{disposition}; filename="{safe_ascii}"; '
            f"filename*=UTF-8''{quote(version.original_filename)}"
        ),
        "X-Content-Type-Options": "nosniff",
        "Content-Security-Policy": "default-src 'none'; sandbox",
    }
    return FileResponse(path, media_type=version.mime_type, headers=headers)


@router.get("/{document_id}/versions/{version_id}/download")
async def download_version(
    document_id: uuid.UUID,
    version_id: uuid.UUID,
    actor: Downloader,
    database: DatabaseSession,
    settings: Annotated[Settings, Depends(get_settings)],
) -> FileResponse:
    _, version = await require_version(database, document_id, version_id, actor)
    return file_response(version, settings, False)


@router.get("/{document_id}/versions/{version_id}/preview")
async def preview_version(
    document_id: uuid.UUID,
    version_id: uuid.UUID,
    actor: Downloader,
    database: DatabaseSession,
    settings: Annotated[Settings, Depends(get_settings)],
) -> FileResponse:
    _, version = await require_version(database, document_id, version_id, actor)
    if version.file_extension not in {"pdf", "png", "jpg", "jpeg", "txt"}:
        raise AppError(
            415, "PREVIEW_NOT_SUPPORTED", "Định dạng này chưa hỗ trợ xem trước trực tiếp."
        )
    return file_response(version, settings, True)

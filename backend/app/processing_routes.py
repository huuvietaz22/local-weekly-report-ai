import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from redis import Redis
from rq import Queue, Retry
from sqlalchemy import func, select

from app.auth_dependencies import CsrfSession, require_permission
from app.config import Settings, get_settings
from app.dependencies import DatabaseSession
from app.document_routes import require_document
from app.document_service import can_manage_document
from app.domain_service import page_meta
from app.errors import AppError
from app.models import (
    DocumentChunk,
    DocumentContentRevision,
    DocumentExtraction,
    DocumentVersion,
    ProcessingJob,
    User,
)
from app.processing_schemas import (
    ChunkPage,
    ChunkResponse,
    ChunkUpdateRequest,
    ExtractionContentResponse,
    ProcessingJobPage,
    ProcessingJobResponse,
    ProcessingStatusResponse,
    RevisionResponse,
    SearchMatch,
    SearchPage,
)

router = APIRouter(tags=["document-processing"])
ProcessingReader = Annotated[User, Depends(require_permission("document_processing.read"))]
ProcessingRunner = Annotated[User, Depends(require_permission("document_processing.run"))]
ProcessingCanceller = Annotated[User, Depends(require_permission("document_processing.cancel"))]
ContentReader = Annotated[User, Depends(require_permission("document_content.read"))]
ContentSearcher = Annotated[User, Depends(require_permission("document_content.search"))]
ContentEditor = Annotated[User, Depends(require_permission("document_content.update"))]
RevisionReader = Annotated[User, Depends(require_permission("document_content.revisions.read"))]
RevisionRestorer = Annotated[
    User, Depends(require_permission("document_content.revisions.restore"))
]


def job_response(job: ProcessingJob) -> ProcessingJobResponse:
    result = ProcessingJobResponse.model_validate(job, from_attributes=True)
    result.can_cancel = job.status in {"queued", "retrying"}
    result.can_retry = (
        job.status in {"failed", "cancelled"} and job.attempt_count < job.max_attempts
    )
    return result


@router.get("/api/processing-jobs", response_model=ProcessingJobPage)
async def list_jobs(
    database: DatabaseSession,
    actor: ProcessingReader,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    status: str | None = None,
    job_type: str | None = None,
    document_id: uuid.UUID | None = None,
) -> ProcessingJobPage:
    query = select(ProcessingJob)
    if not any(role.name == "Administrator" for role in actor.roles):
        query = query.where(ProcessingJob.created_by == actor.id)
    if status:
        query = query.where(ProcessingJob.status == status)
    if job_type:
        query = query.where(ProcessingJob.job_type == job_type)
    if document_id:
        query = query.where(ProcessingJob.document_id == document_id)
    total = (
        await database.execute(select(func.count()).select_from(query.subquery()))
    ).scalar_one()
    items = (
        await database.scalars(
            query.order_by(ProcessingJob.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()
    return ProcessingJobPage(
        items=[job_response(item) for item in items], meta=page_meta(total, page, page_size)
    )


def enqueue_rq_job(job_id: uuid.UUID, settings: Settings) -> None:
    connection = Redis.from_url(settings.redis_url)
    try:
        Queue("document-processing", connection=connection).enqueue(
            "app.processing_worker.process_job_entrypoint",
            str(job_id),
            job_id=str(job_id),
            retry=Retry(max=settings.document_processing_max_retries, interval=[10, 30, 60]),
            job_timeout=settings.document_processing_timeout_seconds,
            result_ttl=3600,
        )
    finally:
        connection.close()


async def require_version(
    database: DatabaseSession,
    document_id: uuid.UUID,
    version_id: uuid.UUID,
) -> DocumentVersion:
    version = await database.get(DocumentVersion, version_id)
    if version is None or version.document_id != document_id:
        raise AppError(404, "DOCUMENT_VERSION_NOT_FOUND", "Không tìm thấy phiên bản tài liệu.")
    return version


async def create_job(
    database: DatabaseSession,
    document_id: uuid.UUID,
    version_id: uuid.UUID,
    actor: User,
    settings: Settings,
    reprocess: bool,
) -> ProcessingJob:
    document = await require_document(database, document_id, actor)
    if not can_manage_document(document, actor):
        raise AppError(403, "DOCUMENT_PROCESSING_DENIED", "Bạn không có quyền xử lý tài liệu này.")
    version = await require_version(database, document_id, version_id)
    active = (
        await database.execute(
            select(ProcessingJob).where(
                ProcessingJob.document_version_id == version_id,
                ProcessingJob.status.in_(["queued", "running", "retrying"]),
            )
        )
    ).scalar_one_or_none()
    if active:
        return active
    now = datetime.now(UTC)
    job = ProcessingJob(
        job_type="document_reprocess" if reprocess else "document_process",
        document_id=document_id,
        document_version_id=version_id,
        status="queued",
        progress=0,
        current_step="queued",
        attempt_count=0,
        max_attempts=settings.document_processing_max_retries,
        queued_at=now,
        created_by=actor.id,
    )
    database.add(job)
    version.processing_status = "pending_processing"
    document.status = "pending_processing"
    await database.commit()
    try:
        enqueue_rq_job(job.id, settings)
    except Exception as exc:
        job.status = "failed"
        job.failed_at = datetime.now(UTC)
        job.error_code = "QUEUE_UNAVAILABLE"
        job.error_message = "Không thể đưa tác vụ vào hàng đợi."
        await database.commit()
        raise AppError(503, "QUEUE_UNAVAILABLE", job.error_message) from exc
    return job


@router.post(
    "/api/documents/{document_id}/versions/{version_id}/process",
    response_model=ProcessingJobResponse,
    status_code=202,
)
async def process_version(
    document_id: uuid.UUID,
    version_id: uuid.UUID,
    database: DatabaseSession,
    actor: ProcessingRunner,
    _: CsrfSession,
    settings: Annotated[Settings, Depends(get_settings)],
) -> ProcessingJobResponse:
    return job_response(await create_job(database, document_id, version_id, actor, settings, False))


@router.post(
    "/api/documents/{document_id}/versions/{version_id}/reprocess",
    response_model=ProcessingJobResponse,
    status_code=202,
)
async def reprocess_version(
    document_id: uuid.UUID,
    version_id: uuid.UUID,
    database: DatabaseSession,
    actor: ProcessingRunner,
    _: CsrfSession,
    settings: Annotated[Settings, Depends(get_settings)],
) -> ProcessingJobResponse:
    return job_response(await create_job(database, document_id, version_id, actor, settings, True))


@router.get("/api/processing-jobs/{job_id}", response_model=ProcessingJobResponse)
async def get_job(
    job_id: uuid.UUID, database: DatabaseSession, actor: ProcessingReader
) -> ProcessingJobResponse:
    job = await database.get(ProcessingJob, job_id)
    if job is None:
        raise AppError(404, "PROCESSING_JOB_NOT_FOUND", "Không tìm thấy tác vụ xử lý.")
    await require_document(database, job.document_id, actor)
    return job_response(job)


@router.post("/api/processing-jobs/{job_id}/cancel", response_model=ProcessingJobResponse)
async def cancel_job(
    job_id: uuid.UUID,
    database: DatabaseSession,
    actor: ProcessingCanceller,
    _: CsrfSession,
) -> ProcessingJobResponse:
    job = await database.get(ProcessingJob, job_id, with_for_update=True)
    if job is None:
        raise AppError(404, "PROCESSING_JOB_NOT_FOUND", "Không tìm thấy tác vụ xử lý.")
    document = await require_document(database, job.document_id, actor)
    if not can_manage_document(document, actor):
        raise AppError(403, "DOCUMENT_PROCESSING_DENIED", "Bạn không có quyền hủy tác vụ này.")
    if job.status not in {"queued", "retrying"}:
        raise AppError(409, "JOB_CANNOT_CANCEL", "Chỉ có thể hủy tác vụ đang chờ an toàn.")
    connection = Redis.from_url(get_settings().redis_url)
    try:
        rq_job = Queue("document-processing", connection=connection).fetch_job(str(job.id))
        if rq_job is not None:
            rq_job.cancel()
    finally:
        connection.close()
    job.status = "cancelled"
    job.current_step = "cancelled"
    job.error_code = "JOB_CANCELLED"
    job.error_message = "Tác vụ đã được người dùng hủy."
    await database.commit()
    return job_response(job)


@router.get(
    "/api/documents/{document_id}/versions/{version_id}/processing-status",
    response_model=ProcessingStatusResponse,
)
async def get_processing_status(
    document_id: uuid.UUID,
    version_id: uuid.UUID,
    database: DatabaseSession,
    actor: ProcessingReader,
) -> ProcessingStatusResponse:
    await require_document(database, document_id, actor)
    version = await require_version(database, document_id, version_id)
    job = (
        await database.execute(
            select(ProcessingJob)
            .where(ProcessingJob.document_version_id == version_id)
            .order_by(ProcessingJob.created_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    return ProcessingStatusResponse(
        document_id=document_id,
        version_id=version_id,
        processing_status=version.processing_status,
        latest_job=job_response(job) if job else None,
    )


async def require_extraction(
    database: DatabaseSession, version_id: uuid.UUID
) -> DocumentExtraction:
    extraction = (
        await database.execute(
            select(DocumentExtraction).where(DocumentExtraction.document_version_id == version_id)
        )
    ).scalar_one_or_none()
    if extraction is None:
        raise AppError(404, "EXTRACTION_NOT_FOUND", "Phiên bản chưa có nội dung trích xuất.")
    return extraction


async def require_chunk(
    database: DatabaseSession, document_id: uuid.UUID, version_id: uuid.UUID, chunk_id: uuid.UUID
) -> DocumentChunk:
    chunk = await database.get(DocumentChunk, chunk_id)
    if chunk is None or chunk.document_id != document_id or chunk.document_version_id != version_id:
        raise AppError(404, "DOCUMENT_CHUNK_NOT_FOUND", "Không tìm thấy đoạn nội dung.")
    return chunk


async def current_revisions(
    database: DatabaseSession, chunk_ids: list[uuid.UUID]
) -> dict[uuid.UUID, DocumentContentRevision]:
    if not chunk_ids:
        return {}
    revisions = (
        await database.scalars(
            select(DocumentContentRevision).where(
                DocumentContentRevision.chunk_id.in_(chunk_ids),
                DocumentContentRevision.is_current.is_(True),
            )
        )
    ).all()
    return {item.chunk_id: item for item in revisions}


@router.get(
    "/api/documents/{document_id}/versions/{version_id}/content",
    response_model=ExtractionContentResponse,
)
async def get_content(
    document_id: uuid.UUID,
    version_id: uuid.UUID,
    database: DatabaseSession,
    actor: ContentReader,
) -> ExtractionContentResponse:
    await require_document(database, document_id, actor)
    await require_version(database, document_id, version_id)
    item = await require_extraction(database, version_id)
    return ExtractionContentResponse(
        document_id=document_id,
        version_id=version_id,
        extraction_method=item.extraction_method,
        detected_language=item.detected_language,
        is_scanned=item.is_scanned,
        page_count=item.page_count,
        total_characters=item.total_characters,
        total_words=item.total_words,
        normalized_text=item.normalized_text,
        content_hash=item.content_hash,
        status=item.status,
    )


@router.get("/api/documents/{document_id}/versions/{version_id}/chunks", response_model=ChunkPage)
async def get_chunks(
    document_id: uuid.UUID,
    version_id: uuid.UUID,
    database: DatabaseSession,
    actor: ContentReader,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    source_type: str | None = None,
    page_number: int | None = None,
    slide_number: int | None = None,
    sheet_name: str | None = None,
) -> ChunkPage:
    await require_document(database, document_id, actor)
    await require_version(database, document_id, version_id)
    extraction = await require_extraction(database, version_id)
    query = select(DocumentChunk).where(DocumentChunk.extraction_id == extraction.id)
    if source_type:
        query = query.where(DocumentChunk.source_type == source_type)
    if page_number is not None:
        query = query.where(DocumentChunk.page_number == page_number)
    if slide_number is not None:
        query = query.where(DocumentChunk.slide_number == slide_number)
    if sheet_name:
        query = query.where(DocumentChunk.sheet_name == sheet_name)
    total = (
        await database.execute(select(func.count()).select_from(query.subquery()))
    ).scalar_one()
    items = (
        (
            await database.execute(
                query.order_by(DocumentChunk.chunk_index)
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
        )
        .scalars()
        .all()
    )
    revisions = await current_revisions(database, [item.id for item in items])
    revision_counts: dict[uuid.UUID, int] = {}
    if items:
        count_rows = (
            await database.execute(
                select(DocumentContentRevision.chunk_id, func.count())
                .where(DocumentContentRevision.chunk_id.in_([item.id for item in items]))
                .group_by(DocumentContentRevision.chunk_id)
            )
        ).all()
        revision_counts = {chunk_id: count for chunk_id, count in count_rows}
    return ChunkPage(
        items=[
            ChunkResponse(
                id=item.id,
                chunk_index=item.chunk_index,
                content=revisions[item.id].revised_content
                if item.id in revisions
                else item.content,
                source_type=item.source_type,
                page_number=item.page_number,
                slide_number=item.slide_number,
                sheet_name=item.sheet_name,
                cell_range=item.cell_range,
                paragraph_index=item.paragraph_index,
                table_index=item.table_index,
                metadata=item.source_metadata,
                character_count=item.character_count,
                word_count=item.word_count,
                content_hash=item.content_hash,
                original_content=item.content,
                is_revised=item.id in revisions,
                revision_count=revision_counts.get(item.id, 0),
                last_edited_by=revisions[item.id].edited_by if item.id in revisions else None,
                last_edited_at=revisions[item.id].edited_at if item.id in revisions else None,
            )
            for item in items
        ],
        meta=page_meta(total, page, page_size),
    )


@router.get(
    "/api/documents/{document_id}/versions/{version_id}/content/search", response_model=SearchPage
)
async def search_content(
    document_id: uuid.UUID,
    version_id: uuid.UUID,
    database: DatabaseSession,
    actor: ContentSearcher,
    q: Annotated[str, Query(min_length=1, max_length=200)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 20,
) -> SearchPage:
    await require_document(database, document_id, actor)
    await require_version(database, document_id, version_id)
    extraction = await require_extraction(database, version_id)
    chunks = (
        await database.scalars(
            select(DocumentChunk)
            .where(DocumentChunk.extraction_id == extraction.id)
            .order_by(DocumentChunk.chunk_index)
        )
    ).all()
    revisions = await current_revisions(database, [item.id for item in chunks])
    needle = q.casefold()
    matches: list[SearchMatch] = []
    for chunk in chunks:
        content = revisions[chunk.id].revised_content if chunk.id in revisions else chunk.content
        position = content.casefold().find(needle)
        if position >= 0:
            start = max(0, position - 100)
            end = min(len(content), position + len(q) + 100)
            matches.append(
                SearchMatch(
                    chunk_id=chunk.id,
                    content=content[start:end],
                    match_start=position - start,
                    match_end=position - start + len(q),
                    source_type=chunk.source_type,
                    page_number=chunk.page_number,
                    slide_number=chunk.slide_number,
                    sheet_name=chunk.sheet_name,
                    cell_range=chunk.cell_range,
                )
            )
    total = len(matches)
    return SearchPage(
        items=matches[(page - 1) * page_size : page * page_size],
        meta=page_meta(total, page, page_size),
    )


def revision_response(item: DocumentContentRevision) -> RevisionResponse:
    return RevisionResponse.model_validate(item, from_attributes=True)


async def save_revision(
    database: DatabaseSession,
    chunk: DocumentChunk,
    actor: User,
    content: str,
    reason: str | None,
    expected_revision: int,
    restored_from: uuid.UUID | None = None,
) -> DocumentContentRevision:
    await database.execute(
        select(DocumentChunk.id).where(DocumentChunk.id == chunk.id).with_for_update()
    )
    current = (
        await database.execute(
            select(DocumentContentRevision).where(
                DocumentContentRevision.chunk_id == chunk.id,
                DocumentContentRevision.is_current.is_(True),
            )
        )
    ).scalar_one_or_none()
    actual = current.revision_number if current else 0
    if actual != expected_revision:
        raise AppError(409, "REVISION_CONFLICT", "Nội dung đã được người khác cập nhật.")
    if current:
        current.is_current = False
    now = datetime.now(UTC)
    item = DocumentContentRevision(
        document_id=chunk.document_id,
        document_version_id=chunk.document_version_id,
        extraction_id=chunk.extraction_id,
        chunk_id=chunk.id,
        source_type=chunk.source_type,
        page_number=chunk.page_number,
        slide_number=chunk.slide_number,
        sheet_name=chunk.sheet_name,
        cell_range=chunk.cell_range,
        original_content=chunk.content,
        revised_content=content,
        revision_number=actual + 1,
        revision_reason=reason,
        edited_by=actor.id,
        edited_at=now,
        restored_from_revision_id=restored_from,
        is_current=True,
    )
    database.add(item)
    await database.commit()
    return item


@router.patch(
    "/api/documents/{document_id}/versions/{version_id}/chunks/{chunk_id}",
    response_model=RevisionResponse,
)
async def update_chunk(
    document_id: uuid.UUID,
    version_id: uuid.UUID,
    chunk_id: uuid.UUID,
    payload: ChunkUpdateRequest,
    database: DatabaseSession,
    actor: ContentEditor,
    _: CsrfSession,
    settings: Annotated[Settings, Depends(get_settings)],
) -> RevisionResponse:
    document = await require_document(database, document_id, actor)
    if not can_manage_document(document, actor):
        raise AppError(403, "DOCUMENT_CONTENT_UPDATE_DENIED", "Bạn không có quyền sửa nội dung.")
    await require_version(database, document_id, version_id)
    chunk = await require_chunk(database, document_id, version_id, chunk_id)
    if len(payload.content) > settings.document_content_max_length:
        raise AppError(422, "CONTENT_TOO_LONG", "Nội dung chỉnh sửa vượt giới hạn.")
    return revision_response(
        await save_revision(
            database,
            chunk,
            actor,
            payload.content,
            payload.revision_reason,
            payload.expected_revision,
        )
    )


@router.get(
    "/api/documents/{document_id}/versions/{version_id}/chunks/{chunk_id}/revisions",
    response_model=list[RevisionResponse],
)
async def get_revisions(
    document_id: uuid.UUID,
    version_id: uuid.UUID,
    chunk_id: uuid.UUID,
    database: DatabaseSession,
    actor: RevisionReader,
) -> list[RevisionResponse]:
    await require_document(database, document_id, actor)
    await require_version(database, document_id, version_id)
    await require_chunk(database, document_id, version_id, chunk_id)
    items = (
        await database.scalars(
            select(DocumentContentRevision)
            .where(DocumentContentRevision.chunk_id == chunk_id)
            .order_by(DocumentContentRevision.revision_number.desc())
        )
    ).all()
    return [revision_response(item) for item in items]


@router.post(
    "/api/documents/{document_id}/versions/{version_id}/chunks/{chunk_id}/restore/{revision_id}",
    response_model=RevisionResponse,
)
async def restore_revision(
    document_id: uuid.UUID,
    version_id: uuid.UUID,
    chunk_id: uuid.UUID,
    revision_id: uuid.UUID,
    expected_revision: int,
    database: DatabaseSession,
    actor: RevisionRestorer,
    _: CsrfSession,
) -> RevisionResponse:
    document = await require_document(database, document_id, actor)
    if not can_manage_document(document, actor):
        raise AppError(403, "DOCUMENT_CONTENT_RESTORE_DENIED", "Bạn không có quyền khôi phục.")
    chunk = await require_chunk(database, document_id, version_id, chunk_id)
    target = await database.get(DocumentContentRevision, revision_id)
    if target is None or target.chunk_id != chunk.id:
        raise AppError(404, "REVISION_NOT_FOUND", "Không tìm thấy bản chỉnh sửa.")
    return revision_response(
        await save_revision(
            database,
            chunk,
            actor,
            target.revised_content,
            "Khôi phục bản chỉnh sửa cũ",
            expected_revision,
            target.id,
        )
    )


@router.post(
    "/api/documents/{document_id}/versions/{version_id}/chunks/{chunk_id}/restore-original",
    response_model=RevisionResponse,
)
async def restore_original(
    document_id: uuid.UUID,
    version_id: uuid.UUID,
    chunk_id: uuid.UUID,
    expected_revision: int,
    database: DatabaseSession,
    actor: RevisionRestorer,
    _: CsrfSession,
) -> RevisionResponse:
    document = await require_document(database, document_id, actor)
    if not can_manage_document(document, actor):
        raise AppError(403, "DOCUMENT_CONTENT_RESTORE_DENIED", "Bạn không có quyền khôi phục.")
    chunk = await require_chunk(database, document_id, version_id, chunk_id)
    return revision_response(
        await save_revision(
            database,
            chunk,
            actor,
            chunk.content,
            "Khôi phục nội dung máy trích xuất",
            expected_revision,
        )
    )

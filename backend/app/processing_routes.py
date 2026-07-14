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
from app.models import DocumentChunk, DocumentExtraction, DocumentVersion, ProcessingJob, User
from app.processing_schemas import (
    ChunkPage,
    ChunkResponse,
    ExtractionContentResponse,
    ProcessingJobResponse,
    ProcessingStatusResponse,
)

router = APIRouter(tags=["document-processing"])
ProcessingReader = Annotated[User, Depends(require_permission("document_processing.read"))]
ProcessingRunner = Annotated[User, Depends(require_permission("document_processing.run"))]


def job_response(job: ProcessingJob) -> ProcessingJobResponse:
    return ProcessingJobResponse.model_validate(job, from_attributes=True)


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


@router.get(
    "/api/documents/{document_id}/versions/{version_id}/content",
    response_model=ExtractionContentResponse,
)
async def get_content(
    document_id: uuid.UUID,
    version_id: uuid.UUID,
    database: DatabaseSession,
    actor: ProcessingReader,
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
    actor: ProcessingReader,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> ChunkPage:
    await require_document(database, document_id, actor)
    await require_version(database, document_id, version_id)
    extraction = await require_extraction(database, version_id)
    query = select(DocumentChunk).where(DocumentChunk.extraction_id == extraction.id)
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
    return ChunkPage(
        items=[
            ChunkResponse(
                id=item.id,
                chunk_index=item.chunk_index,
                content=item.content,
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
            )
            for item in items
        ],
        meta=page_meta(total, page, page_size),
    )

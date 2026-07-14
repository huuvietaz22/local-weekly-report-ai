import asyncio
import uuid
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import Settings, get_settings
from app.extractors import ExtractorRegistry
from app.extractors.base import ExtractionError, normalize_text, stable_hash
from app.models import Document, DocumentChunk, DocumentExtraction, DocumentVersion, ProcessingJob
from app.processing_extractors import chunk_units


async def _progress(database: AsyncSession, job: ProcessingJob, value: int, step: str) -> None:
    job.progress = value
    job.current_step = step
    await database.commit()


def _safe_path(settings: Settings, relative_path: str) -> Path:
    root = Path(settings.document_storage_path).resolve()
    path = (root / relative_path).resolve()
    if not path.is_relative_to(root):
        raise ExtractionError("INVALID_STORAGE_PATH", "Đường dẫn lưu trữ không hợp lệ.")
    return path


async def process_job(
    job_id: uuid.UUID,
    factory: async_sessionmaker[AsyncSession],
    settings: Settings,
) -> None:
    async with factory() as database:
        job = await database.get(ProcessingJob, job_id)
        if job is None or job.status == "completed":
            return
        job.status = "running"
        job.started_at = datetime.now(UTC)
        job.attempt_count += 1
        try:
            await _progress(database, job, 5, "validating")
            version = await database.get(DocumentVersion, job.document_version_id)
            document = await database.get(Document, job.document_id)
            if version is None or document is None or version.document_id != document.id:
                raise ExtractionError("VERSION_NOT_FOUND", "Không tìm thấy phiên bản tài liệu.")
            path = _safe_path(settings, version.storage_path)
            if not path.is_file():
                raise ExtractionError("FILE_NOT_FOUND", "Không tìm thấy file trong kho lưu trữ.")
            await _progress(database, job, 10, "detecting_type")
            await _progress(database, job, 15, "opening_file")
            result = ExtractorRegistry(settings).extract(path, version.file_extension)
            await _progress(database, job, 55, "extracting_text")
            raw_text = result.raw_text
            normalized = result.normalized_text
            await _progress(database, job, 80, "normalizing")
            chunks = chunk_units(
                result.units, settings.document_chunk_size, settings.document_chunk_overlap
            )
            await _progress(database, job, 88, "chunking")
            existing_id = (
                await database.execute(
                    select(DocumentExtraction.id).where(
                        DocumentExtraction.document_version_id == version.id
                    )
                )
            ).scalar_one_or_none()
            if existing_id:
                await database.execute(
                    delete(DocumentChunk).where(DocumentChunk.extraction_id == existing_id)
                )
                await database.execute(
                    delete(DocumentExtraction).where(DocumentExtraction.id == existing_id)
                )
                await database.flush()
            now = datetime.now(UTC)
            extraction = DocumentExtraction(
                document_id=document.id,
                document_version_id=version.id,
                extraction_method=result.extraction_method,
                detected_language=result.detected_language,
                is_scanned=result.is_scanned,
                page_count=result.page_count,
                slide_count=result.slide_count,
                sheet_count=result.sheet_count,
                total_characters=len(normalized),
                total_words=len(normalized.split()),
                raw_text=raw_text,
                normalized_text=normalized,
                content_hash=stable_hash(normalized),
                status="completed",
                extractor_version="4B.1",
                ocr_engine=result.ocr_engine,
                ocr_languages=settings.ocr_languages if result.ocr_engine else None,
                confidence_score=result.confidence_score,
                processing_started_at=job.started_at or now,
                processing_completed_at=now,
            )
            database.add(extraction)
            await database.flush()
            for index, (content, unit) in enumerate(chunks):
                database.add(
                    DocumentChunk(
                        document_id=document.id,
                        document_version_id=version.id,
                        extraction_id=extraction.id,
                        chunk_index=index,
                        content=content,
                        normalized_content=normalize_text(content),
                        source_type=unit.source_type,
                        page_number=unit.page_number,
                        slide_number=unit.slide_number,
                        sheet_name=unit.sheet_name,
                        cell_range=unit.cell_range,
                        paragraph_index=unit.paragraph_index,
                        table_index=unit.table_index,
                        source_metadata={
                            **unit.metadata,
                            "row_index": unit.row_index,
                            "warnings": result.warnings,
                        },
                        character_count=len(content),
                        word_count=len(content.split()),
                        content_hash=stable_hash(content),
                    )
                )
            version.processing_status = "processed"
            version.processing_error = None
            document.status = "processed"
            await _progress(database, job, 95, "saving")
            job.status = "completed"
            job.progress = 100
            job.current_step = "completed"
            job.completed_at = datetime.now(UTC)
            job.error_code = None
            job.error_message = None
            await database.commit()
        except Exception as exc:
            await database.rollback()
            job = await database.get(ProcessingJob, job_id)
            if job is not None:
                code = exc.code if isinstance(exc, ExtractionError) else "PROCESSING_FAILED"
                job.status = "failed"
                job.failed_at = datetime.now(UTC)
                job.error_code = code
                job.error_message = (
                    str(exc)[:500]
                    if isinstance(exc, ExtractionError)
                    else "Xử lý tài liệu thất bại."
                )
                version = await database.get(DocumentVersion, job.document_version_id)
                if version:
                    version.processing_status = "processing_failed"
                    version.processing_error = job.error_message
                await database.commit()


async def _run_entrypoint(job_id: uuid.UUID, settings: Settings) -> None:
    engine = create_async_engine(settings.database_url, pool_pre_ping=True)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    try:
        await process_job(job_id, factory, settings)
    finally:
        await engine.dispose()


def process_job_entrypoint(job_id: str) -> None:
    settings = get_settings()
    asyncio.run(_run_entrypoint(uuid.UUID(job_id), settings))

import uuid
from datetime import UTC, datetime
from pathlib import Path

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import Settings
from app.models import (
    Document,
    DocumentChunk,
    DocumentExtraction,
    DocumentType,
    DocumentVersion,
    ProcessingJob,
    User,
)
from app.processing_worker import process_job


async def _processing_fixture(
    factory: async_sessionmaker[AsyncSession], storage: Path, missing: bool = False
) -> tuple[uuid.UUID, uuid.UUID, uuid.UUID]:
    async with factory() as database:
        admin = (await database.execute(select(User).where(User.username == "admin"))).scalar_one()
        document_type = DocumentType(
            code=f"TXT-{uuid.uuid4().hex[:8]}",
            name=f"Văn bản {uuid.uuid4().hex[:8]}",
            description=None,
            is_active=True,
            created_by=admin.id,
            deleted_at=None,
        )
        database.add(document_type)
        await database.flush()
        document_id, version_id, job_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
        relative = f"2026/07/{document_id}/{version_id}/sample.txt"
        if not missing:
            path = storage / relative
            path.parent.mkdir(parents=True)
            path.write_text("Báo cáo tuần\nHoàn thành nền tảng worker Redis.", encoding="utf-8")
        now = datetime.now(UTC)
        document = Document(
            id=document_id,
            title="Báo cáo thử nghiệm",
            description=None,
            document_type_id=document_type.id,
            department_id=None,
            project_id=None,
            owner_id=admin.id,
            uploaded_by=admin.id,
            document_date=None,
            source=None,
            confidentiality_level="internal",
            status="pending_processing",
            current_version_id=None,
            is_active=True,
            created_by=admin.id,
            updated_by=admin.id,
            deleted_at=None,
        )
        version = DocumentVersion(
            id=version_id,
            document_id=document_id,
            version_number=1,
            original_filename="bao-cao.txt",
            stored_filename="sample.txt",
            storage_path=relative,
            file_extension="txt",
            mime_type="text/plain",
            file_size=50,
            sha256="0" * 64,
            processing_status="pending_processing",
            processing_error=None,
            uploaded_by=admin.id,
            uploaded_at=now,
            created_at=now,
        )
        database.add(document)
        await database.flush()
        database.add(version)
        await database.flush()
        document.current_version_id = version.id
        database.add(
            ProcessingJob(
                id=job_id,
                job_type="document_process",
                document_id=document_id,
                document_version_id=version_id,
                status="queued",
                progress=0,
                current_step="queued",
                attempt_count=0,
                max_attempts=3,
                queued_at=now,
                created_by=admin.id,
            )
        )
        await database.commit()
        return document_id, version_id, job_id


@pytest.mark.asyncio
async def test_worker_extracts_chunks_and_reprocesses_without_duplicates(
    database_factory: async_sessionmaker[AsyncSession], tmp_path: Path
) -> None:
    document_id, version_id, job_id = await _processing_fixture(database_factory, tmp_path)
    settings = Settings(
        document_storage_path=str(tmp_path), document_chunk_size=24, document_chunk_overlap=4
    )
    await process_job(job_id, database_factory, settings)
    async with database_factory() as database:
        job = await database.get(ProcessingJob, job_id)
        extraction = (
            await database.execute(
                select(DocumentExtraction).where(
                    DocumentExtraction.document_version_id == version_id
                )
            )
        ).scalar_one()
        count = (
            await database.execute(
                select(func.count(DocumentChunk.id)).where(
                    DocumentChunk.extraction_id == extraction.id
                )
            )
        ).scalar_one()
        assert job and (job.status, job.progress, job.current_step) == (
            "completed",
            100,
            "completed",
        )
        assert "worker Redis" in extraction.normalized_text
        assert count >= 2
        second_job = ProcessingJob(
            job_type="document_reprocess",
            document_id=document_id,
            document_version_id=version_id,
            status="queued",
            progress=0,
            current_step="queued",
            attempt_count=0,
            max_attempts=3,
            queued_at=datetime.now(UTC),
            created_by=job.created_by,
        )
        database.add(second_job)
        await database.commit()
        second_id = second_job.id
    await process_job(second_id, database_factory, settings)
    async with database_factory() as database:
        extraction_count = (
            await database.execute(
                select(func.count(DocumentExtraction.id)).where(
                    DocumentExtraction.document_version_id == version_id
                )
            )
        ).scalar_one()
        assert extraction_count == 1


@pytest.mark.asyncio
async def test_missing_file_marks_job_failed(
    database_factory: async_sessionmaker[AsyncSession], tmp_path: Path
) -> None:
    _, _, job_id = await _processing_fixture(database_factory, tmp_path, missing=True)
    await process_job(job_id, database_factory, Settings(document_storage_path=str(tmp_path)))
    async with database_factory() as database:
        job = await database.get(ProcessingJob, job_id)
        assert job and job.status == "failed"
        assert job.error_code == "FILE_NOT_FOUND"


@pytest.mark.asyncio
async def test_content_search_revision_conflict_and_restore(
    client: AsyncClient,
    database_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    document_id, version_id, job_id = await _processing_fixture(database_factory, tmp_path)
    await process_job(
        job_id,
        database_factory,
        Settings(
            document_storage_path=str(tmp_path),
            document_chunk_size=200,
            document_chunk_overlap=20,
        ),
    )
    login = await client.post(
        "/api/auth/login", json={"username": "admin", "password": "Admin123!Test"}
    )
    assert login.status_code == 200
    csrf = client.cookies["csrf_token"]
    chunks = await client.get(
        f"/api/documents/{document_id}/versions/{version_id}/chunks?page_size=10"
    )
    assert chunks.status_code == 200, chunks.text
    chunk = chunks.json()["items"][0]
    search = await client.get(
        f"/api/documents/{document_id}/versions/{version_id}/content/search",
        params={"q": "worker"},
    )
    assert search.status_code == 200, search.text
    assert search.json()["meta"]["total"] == 1
    path = f"/api/documents/{document_id}/versions/{version_id}/chunks/{chunk['id']}"
    first = await client.patch(
        path,
        json={"content": "Nội dung đã hiệu chỉnh", "expected_revision": 0},
        headers={"X-CSRF-Token": csrf},
    )
    assert first.status_code == 200 and first.json()["revision_number"] == 1
    conflict = await client.patch(
        path,
        json={"content": "Ghi đè cũ", "expected_revision": 0},
        headers={"X-CSRF-Token": csrf},
    )
    assert conflict.status_code == 409
    restored = await client.post(
        f"{path}/restore-original",
        params={"expected_revision": 1},
        headers={"X-CSRF-Token": csrf},
    )
    assert restored.status_code == 200 and restored.json()["revision_number"] == 2
    refreshed = await client.get(
        f"/api/documents/{document_id}/versions/{version_id}/chunks?page_size=10"
    )
    assert refreshed.json()["items"][0]["content"] == chunk["original_content"]
    assert refreshed.json()["items"][0]["revision_count"] == 2

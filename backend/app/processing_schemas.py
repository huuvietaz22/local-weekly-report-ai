import uuid
from datetime import datetime

from pydantic import BaseModel

from app.domain_schemas import PageMeta


class ProcessingJobResponse(BaseModel):
    id: uuid.UUID
    document_id: uuid.UUID
    document_version_id: uuid.UUID
    job_type: str
    status: str
    progress: int
    current_step: str
    attempt_count: int
    max_attempts: int
    queued_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
    failed_at: datetime | None
    error_code: str | None
    error_message: str | None


class ProcessingStatusResponse(BaseModel):
    document_id: uuid.UUID
    version_id: uuid.UUID
    processing_status: str
    latest_job: ProcessingJobResponse | None


class ExtractionContentResponse(BaseModel):
    document_id: uuid.UUID
    version_id: uuid.UUID
    extraction_method: str
    detected_language: str | None
    is_scanned: bool
    page_count: int | None
    total_characters: int
    total_words: int
    normalized_text: str
    content_hash: str
    status: str


class ChunkResponse(BaseModel):
    id: uuid.UUID
    chunk_index: int
    content: str
    source_type: str
    page_number: int | None
    slide_number: int | None
    sheet_name: str | None
    cell_range: str | None
    paragraph_index: int | None
    table_index: int | None
    metadata: dict[str, object]
    character_count: int
    word_count: int
    content_hash: str


class ChunkPage(BaseModel):
    items: list[ChunkResponse]
    meta: PageMeta

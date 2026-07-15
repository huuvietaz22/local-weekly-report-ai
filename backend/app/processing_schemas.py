import uuid
from datetime import datetime

from pydantic import BaseModel, Field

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
    can_retry: bool = False
    can_cancel: bool = False
    updated_at: datetime


class ProcessingJobPage(BaseModel):
    items: list[ProcessingJobResponse]
    meta: PageMeta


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
    original_content: str
    is_revised: bool
    revision_count: int
    last_edited_by: uuid.UUID | None
    last_edited_at: datetime | None


class ChunkPage(BaseModel):
    items: list[ChunkResponse]
    meta: PageMeta


class ChunkUpdateRequest(BaseModel):
    content: str = Field(min_length=1)
    revision_reason: str | None = Field(default=None, max_length=500)
    expected_revision: int = Field(ge=0)


class RevisionResponse(BaseModel):
    id: uuid.UUID
    chunk_id: uuid.UUID
    revision_number: int
    original_content: str
    revised_content: str
    revision_reason: str | None
    edited_by: uuid.UUID
    edited_at: datetime
    restored_from_revision_id: uuid.UUID | None
    is_current: bool


class SearchMatch(BaseModel):
    chunk_id: uuid.UUID
    content: str
    match_start: int
    match_end: int
    source_type: str
    page_number: int | None
    slide_number: int | None
    sheet_name: str | None
    cell_range: str | None


class SearchPage(BaseModel):
    items: list[SearchMatch]
    meta: PageMeta

import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.domain_schemas import (
    DepartmentResponse,
    PageMeta,
    ProjectResponse,
    TagResponse,
    UserSummary,
)

Confidentiality = Literal["public", "internal", "confidential", "restricted"]
DocumentStatus = Literal[
    "uploaded", "pending_processing", "processing", "processed", "processing_failed", "archived"
]


class DocumentTypeCreate(BaseModel):
    code: str = Field(min_length=2, max_length=50, pattern=r"^[A-Za-z0-9_-]+$")
    name: str = Field(min_length=2, max_length=150)
    description: str | None = Field(None, max_length=2000)


class DocumentTypeUpdate(BaseModel):
    name: str | None = Field(None, min_length=2, max_length=150)
    description: str | None = Field(None, max_length=2000)
    is_active: bool | None = None


class DocumentTypeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    code: str
    name: str
    description: str | None
    is_active: bool
    deleted_at: datetime | None
    created_at: datetime
    updated_at: datetime


class DocumentVersionResponse(BaseModel):
    id: uuid.UUID
    document_id: uuid.UUID
    version_number: int
    original_filename: str
    file_extension: str
    mime_type: str
    file_size: int
    sha256: str
    processing_status: str
    processing_error: str | None
    uploaded_by: uuid.UUID
    uploaded_at: datetime
    created_at: datetime


class DocumentActions(BaseModel):
    can_update: bool
    can_delete: bool
    can_restore: bool
    can_download: bool
    can_manage_versions: bool


class DocumentResponse(BaseModel):
    id: uuid.UUID
    title: str
    description: str | None
    document_type_id: uuid.UUID
    department_id: uuid.UUID | None
    project_id: uuid.UUID | None
    owner_id: uuid.UUID
    uploaded_by: uuid.UUID
    document_date: date | None
    source: str | None
    confidentiality_level: Confidentiality
    status: DocumentStatus
    is_active: bool
    document_type: DocumentTypeResponse
    department: DepartmentResponse | None
    project: ProjectResponse | None
    owner: UserSummary
    uploader: UserSummary
    current_version: DocumentVersionResponse | None
    version_count: int
    tags: list[TagResponse]
    actions: DocumentActions
    deleted_at: datetime | None
    created_at: datetime
    updated_at: datetime


class DocumentPage(BaseModel):
    items: list[DocumentResponse]
    meta: PageMeta


class DocumentUpdate(BaseModel):
    title: str | None = Field(None, min_length=2, max_length=255)
    description: str | None = Field(None, max_length=5000)
    document_type_id: uuid.UUID | None = None
    department_id: uuid.UUID | None = None
    project_id: uuid.UUID | None = None
    document_date: date | None = None
    source: str | None = Field(None, max_length=255)
    confidentiality_level: Confidentiality | None = None
    tag_ids: list[uuid.UUID] | None = None


class DuplicateVersionResponse(BaseModel):
    duplicate: bool = True
    document_id: uuid.UUID
    version_id: uuid.UUID
    version_number: int
    sha256: str

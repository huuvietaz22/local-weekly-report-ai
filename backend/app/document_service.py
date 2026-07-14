import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy.sql import Select

from app.auth_service import has_permission
from app.document_schemas import (
    DocumentActions,
    DocumentResponse,
    DocumentTypeResponse,
    DocumentVersionResponse,
)
from app.domain_service import (
    department_response,
    is_administrator,
    project_response,
    tag_response,
    user_summary,
)
from app.models import Department, Document, DocumentVersion, Project, ProjectMember, User


def document_query() -> Select[tuple[Document]]:
    return select(Document).options(
        selectinload(Document.document_type),
        selectinload(Document.department).selectinload(Department.manager),
        selectinload(Document.department).selectinload(Department.members),
        selectinload(Document.project)
        .selectinload(Project.department)
        .selectinload(Department.manager),
        selectinload(Document.project)
        .selectinload(Project.department)
        .selectinload(Department.members),
        selectinload(Document.project).selectinload(Project.owner),
        selectinload(Document.project)
        .selectinload(Project.members)
        .selectinload(ProjectMember.user),
        selectinload(Document.project).selectinload(Project.tags),
        selectinload(Document.owner),
        selectinload(Document.uploader),
        selectinload(Document.versions).selectinload(DocumentVersion.uploader),
        selectinload(Document.current_version),
        selectinload(Document.tags),
    )


async def load_document(database: AsyncSession, document_id: uuid.UUID) -> Document | None:
    return (
        (await database.execute(document_query().where(Document.id == document_id)))
        .scalars()
        .unique()
        .one_or_none()
    )


def has_department_access(document: Document, user: User) -> bool:
    return bool(
        document.department and any(member.id == user.id for member in document.department.members)
    )


def has_project_access(document: Document, user: User) -> bool:
    return bool(
        document.project
        and any(
            member.user_id == user.id and member.is_active for member in document.project.members
        )
    )


def can_read_document(document: Document, user: User) -> bool:
    if is_administrator(user) or document.owner_id == user.id or document.uploaded_by == user.id:
        return True
    project_access = has_project_access(document, user)
    department_access = has_department_access(document, user)
    if document.confidentiality_level == "public":
        return True
    if document.confidentiality_level == "restricted":
        return bool(
            document.project
            and (
                document.project.owner_id == user.id
                or any(
                    m.user_id == user.id and m.is_active and m.project_role == "manager"
                    for m in document.project.members
                )
            )
        )
    return project_access or department_access


def can_manage_document(document: Document, user: User) -> bool:
    if is_administrator(user) or document.owner_id == user.id or document.uploaded_by == user.id:
        return True
    return bool(
        document.project
        and (
            document.project.owner_id == user.id
            or any(
                m.user_id == user.id
                and m.is_active
                and m.project_role in {"manager", "coordinator"}
                for m in document.project.members
            )
        )
    )


def version_response(version: DocumentVersion) -> DocumentVersionResponse:
    return DocumentVersionResponse(
        id=version.id,
        document_id=version.document_id,
        version_number=version.version_number,
        original_filename=version.original_filename,
        file_extension=version.file_extension,
        mime_type=version.mime_type,
        file_size=version.file_size,
        sha256=version.sha256,
        processing_status=version.processing_status,
        processing_error=version.processing_error,
        uploaded_by=version.uploaded_by,
        uploaded_at=version.uploaded_at,
        created_at=version.created_at,
    )


def document_response(document: Document, user: User) -> DocumentResponse:
    manage = can_manage_document(document, user)
    admin = is_administrator(user)
    return DocumentResponse(
        id=document.id,
        title=document.title,
        description=document.description,
        document_type_id=document.document_type_id,
        department_id=document.department_id,
        project_id=document.project_id,
        owner_id=document.owner_id,
        uploaded_by=document.uploaded_by,
        document_date=document.document_date,
        source=document.source,
        confidentiality_level=document.confidentiality_level,
        status=document.status,
        is_active=document.is_active,
        document_type=DocumentTypeResponse.model_validate(document.document_type),
        department=department_response(document.department) if document.department else None,
        project=project_response(document.project) if document.project else None,
        owner=user_summary(document.owner),
        uploader=user_summary(document.uploader),
        current_version=version_response(document.current_version)
        if document.current_version
        else None,
        version_count=len(document.versions),
        tags=[tag_response(tag) for tag in document.tags],
        actions=DocumentActions(
            can_update=manage and has_permission(user, "documents.update"),
            can_delete=manage and has_permission(user, "documents.delete"),
            can_restore=admin and has_permission(user, "documents.restore"),
            can_download=has_permission(user, "documents.download"),
            can_manage_versions=manage and has_permission(user, "documents.manage_versions"),
        ),
        deleted_at=document.deleted_at,
        created_at=document.created_at,
        updated_at=document.updated_at,
    )

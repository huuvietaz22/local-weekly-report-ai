"""Lưu lịch sử chỉnh sửa nội dung trích xuất.

Revision ID: 20260714_05
Revises: 20260714_04
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260714_05"
down_revision: str | None = "20260714_04"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "document_content_revisions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("document_id", sa.Uuid(), nullable=False),
        sa.Column("document_version_id", sa.Uuid(), nullable=False),
        sa.Column("extraction_id", sa.Uuid(), nullable=False),
        sa.Column("chunk_id", sa.Uuid(), nullable=False),
        sa.Column("source_type", sa.String(30), nullable=False),
        sa.Column("page_number", sa.Integer()),
        sa.Column("slide_number", sa.Integer()),
        sa.Column("sheet_name", sa.String(255)),
        sa.Column("cell_range", sa.String(100)),
        sa.Column("original_content", sa.Text(), nullable=False),
        sa.Column("revised_content", sa.Text(), nullable=False),
        sa.Column("revision_number", sa.Integer(), nullable=False),
        sa.Column("revision_reason", sa.String(500)),
        sa.Column("edited_by", sa.Uuid(), nullable=False),
        sa.Column("edited_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("restored_from_revision_id", sa.Uuid()),
        sa.Column("is_current", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["document_version_id"], ["document_versions.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["extraction_id"], ["document_extractions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["chunk_id"], ["document_chunks.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["edited_by"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["restored_from_revision_id"], ["document_content_revisions.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "chunk_id", "revision_number", name="uq_content_revisions_chunk_number"
        ),
    )
    for column in (
        "document_id",
        "document_version_id",
        "extraction_id",
        "chunk_id",
        "edited_at",
        "is_current",
    ):
        op.create_index(
            f"ix_document_content_revisions_{column}", "document_content_revisions", [column]
        )
    op.create_index(
        "uq_document_content_revisions_current_chunk",
        "document_content_revisions",
        ["chunk_id"],
        unique=True,
        postgresql_where=sa.text("is_current"),
    )


def downgrade() -> None:
    op.drop_table("document_content_revisions")

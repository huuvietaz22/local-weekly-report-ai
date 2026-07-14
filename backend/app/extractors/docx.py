from pathlib import Path

from docx import Document

from app.extractors.base import (
    BaseDocumentExtractor,
    ExtractionResult,
    SourceUnit,
    validate_office_archive,
)


class DocxExtractor(BaseDocumentExtractor):
    extensions = frozenset({"docx"})

    def extract(self, path: Path) -> ExtractionResult:
        validate_office_archive(path, self.settings)
        document, units = Document(str(path)), []
        for index, paragraph in enumerate(document.paragraphs):
            if paragraph.text.strip():
                style = paragraph.style.name if paragraph.style else ""
                level = (
                    int(style.split()[-1])
                    if style.startswith("Heading ") and style.split()[-1].isdigit()
                    else 0
                )
                units.append(
                    SourceUnit(
                        paragraph.text,
                        "docx_paragraph",
                        paragraph_index=index,
                        metadata={"style": style, "heading_level": level},
                    )
                )
        for table_index, table in enumerate(document.tables):
            rows = [" | ".join(cell.text.strip() for cell in row.cells) for row in table.rows]
            units.append(
                SourceUnit(
                    "\n".join(rows),
                    "docx_table",
                    table_index=table_index,
                    metadata={"row_count": len(table.rows), "column_count": len(table.columns)},
                )
            )
        for section_index, section in enumerate(document.sections):
            for source_type, paragraphs in (
                ("docx_header", section.header.paragraphs),
                ("docx_footer", section.footer.paragraphs),
            ):
                content = "\n".join(p.text for p in paragraphs if p.text.strip())
                if content:
                    units.append(
                        SourceUnit(content, source_type, metadata={"section_index": section_index})
                    )
        return ExtractionResult(units, "python-docx")

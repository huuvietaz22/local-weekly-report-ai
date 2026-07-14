from pathlib import Path

from pptx import Presentation

from app.extractors.base import (
    BaseDocumentExtractor,
    ExtractionResult,
    SourceUnit,
    validate_office_archive,
)


class PptxExtractor(BaseDocumentExtractor):
    extensions = frozenset({"pptx"})

    def extract(self, path: Path) -> ExtractionResult:
        validate_office_archive(path, self.settings)
        presentation, units, warnings = Presentation(str(path)), [], []
        for slide_number, slide in enumerate(presentation.slides, start=1):
            for shape_index, shape in enumerate(slide.shapes):
                if getattr(shape, "has_text_frame", False) and shape.text.strip():
                    units.append(
                        SourceUnit(
                            shape.text,
                            "pptx_slide",
                            slide_number=slide_number,
                            metadata={"shape_index": shape_index, "shape_name": shape.name},
                        )
                    )
                if getattr(shape, "has_table", False):
                    rows = [" | ".join(cell.text for cell in row.cells) for row in shape.table.rows]
                    units.append(
                        SourceUnit(
                            "\n".join(rows),
                            "pptx_table",
                            slide_number=slide_number,
                            table_index=shape_index,
                            metadata={
                                "row_count": len(shape.table.rows),
                                "column_count": len(shape.table.columns),
                            },
                        )
                    )
            try:
                notes = slide.notes_slide.notes_text_frame.text.strip()
                if notes:
                    units.append(SourceUnit(notes, "pptx_notes", slide_number=slide_number))
            except (AttributeError, ValueError):
                warnings.append(f"Không đọc được speaker notes slide {slide_number}.")
        return ExtractionResult(
            units, "python-pptx", slide_count=len(presentation.slides), warnings=warnings
        )

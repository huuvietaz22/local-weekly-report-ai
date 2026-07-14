from datetime import date, datetime
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

from app.extractors.base import (
    BaseDocumentExtractor,
    ExtractionError,
    ExtractionResult,
    SourceUnit,
    validate_office_archive,
)


class XlsxExtractor(BaseDocumentExtractor):
    extensions = frozenset({"xlsx"})

    def extract(self, path: Path) -> ExtractionResult:
        validate_office_archive(path, self.settings)
        workbook = load_workbook(path, read_only=True, data_only=False)
        try:
            if len(workbook.worksheets) > self.settings.xlsx_max_sheets:
                raise ExtractionError("XLSX_SHEET_LIMIT", "XLSX vượt giới hạn số sheet.")
            units, total_cells = [], 0
            for sheet in workbook.worksheets:
                if (
                    sheet.max_row > self.settings.xlsx_max_rows_per_sheet
                    or sheet.max_column > self.settings.xlsx_max_columns
                ):
                    raise ExtractionError("XLSX_RANGE_LIMIT", "Sheet vượt giới hạn hàng hoặc cột.")
                total_cells += sheet.max_row * sheet.max_column
                if total_cells > self.settings.xlsx_max_cells:
                    raise ExtractionError("XLSX_CELL_LIMIT", "XLSX vượt giới hạn tổng số ô.")
                for row_index, row in enumerate(sheet.iter_rows(), start=1):
                    values, formulas = [], False
                    for cell in row:
                        value = cell.value
                        text = (
                            value.isoformat()
                            if isinstance(value, datetime | date)
                            else ""
                            if value is None
                            else str(value)
                        )
                        formulas = formulas or text.startswith("=")
                        values.append(text)
                    if any(values):
                        cell_range = f"A{row_index}:{get_column_letter(len(values))}{row_index}"
                        units.append(
                            SourceUnit(
                                " | ".join(values),
                                "xlsx_range",
                                sheet_name=sheet.title,
                                cell_range=cell_range,
                                row_index=row_index,
                                metadata={
                                    "sheet_state": sheet.sheet_state,
                                    "start_row": row_index,
                                    "end_row": row_index,
                                    "has_formulas": formulas,
                                },
                            )
                        )
            return ExtractionResult(units, "openpyxl", sheet_count=len(workbook.worksheets))
        finally:
            workbook.close()

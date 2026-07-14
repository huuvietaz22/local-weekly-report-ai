import csv
import io
import re
from pathlib import Path

from charset_normalizer import from_bytes

from app.extractors.base import BaseDocumentExtractor, ExtractionError, ExtractionResult, SourceUnit


def decode_text(path: Path) -> tuple[str, list[str]]:
    raw = path.read_bytes()
    if not raw:
        raise ExtractionError("EMPTY_CONTENT", "File không có nội dung.")
    match = from_bytes(raw).best()
    if match is None:
        return raw.decode("utf-8", errors="replace"), ["Không xác định chắc chắn encoding."]
    warnings = (
        []
        if match.encoding.lower().replace("_", "-").startswith("utf")
        else [f"Encoding: {match.encoding}"]
    )
    return str(match), warnings


class TextExtractor(BaseDocumentExtractor):
    extensions = frozenset({"txt"})

    def extract(self, path: Path) -> ExtractionResult:
        content, warnings = decode_text(path)
        return ExtractionResult([SourceUnit(content, "text_file")], "text", warnings=warnings)


class MarkdownExtractor(BaseDocumentExtractor):
    extensions = frozenset({"md", "markdown"})

    def extract(self, path: Path) -> ExtractionResult:
        content, warnings = decode_text(path)
        units: list[SourceUnit] = []
        heading = None
        level = None
        buffer: list[str] = []
        section = 0
        for line in content.splitlines():
            match = re.match(r"^(#{1,6})\s+(.+)$", line)
            if match:
                if buffer:
                    units.append(
                        SourceUnit(
                            "\n".join(buffer),
                            "markdown_section",
                            metadata={
                                "heading": heading or "",
                                "heading_level": level or 0,
                                "section_index": section,
                            },
                        )
                    )
                section += 1
                heading, level, buffer = match.group(2), len(match.group(1)), [line]
            else:
                buffer.append(line)
        if buffer:
            units.append(
                SourceUnit(
                    "\n".join(buffer),
                    "markdown_section",
                    metadata={
                        "heading": heading or "",
                        "heading_level": level or 0,
                        "section_index": section,
                    },
                )
            )
        return ExtractionResult(units, "markdown", warnings=warnings)


class CsvExtractor(BaseDocumentExtractor):
    extensions = frozenset({"csv"})

    def extract(self, path: Path) -> ExtractionResult:
        content, warnings = decode_text(path)
        try:
            dialect = csv.Sniffer().sniff(content[:8192], delimiters=",;\t|")
        except csv.Error:
            dialect = csv.excel
            warnings.append("Không phát hiện được delimiter; dùng dấu phẩy.")
        rows = list(csv.reader(io.StringIO(content), dialect))
        if len(rows) > self.settings.csv_max_rows:
            raise ExtractionError("CSV_ROW_LIMIT", "CSV vượt giới hạn số hàng.")
        width = max((len(row) for row in rows), default=0)
        if width > self.settings.csv_max_columns:
            raise ExtractionError("CSV_COLUMN_LIMIT", "CSV vượt giới hạn số cột.")
        headers = rows[0] if rows else []
        units = [
            SourceUnit(
                " | ".join(row),
                "csv_table",
                row_index=index,
                cell_range=f"A{index}:{index}",
                metadata={
                    "start_row": index,
                    "end_row": index,
                    "delimiter": dialect.delimiter,
                    "headers": headers,
                    "column_count": len(row),
                    "formula_like_cells": sum(
                        value.startswith(("=", "+", "-", "@")) for value in row
                    ),
                },
            )
            for index, row in enumerate(rows, start=1)
            if any(value.strip() for value in row)
        ]
        return ExtractionResult(
            units, "csv", warnings=warnings, metadata={"delimiter": dialect.delimiter}
        )

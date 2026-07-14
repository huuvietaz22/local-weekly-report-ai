import hashlib
import re
import zipfile
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path

from app.config import Settings


class ExtractionError(Exception):
    def __init__(self, code: str, message: str) -> None:
        self.code = code
        super().__init__(message)


@dataclass(frozen=True)
class SourceUnit:
    content: str
    source_type: str
    page_number: int | None = None
    slide_number: int | None = None
    sheet_name: str | None = None
    cell_range: str | None = None
    paragraph_index: int | None = None
    table_index: int | None = None
    row_index: int | None = None
    metadata: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class ExtractionResult:
    units: list[SourceUnit]
    extraction_method: str
    detected_language: str | None = None
    is_scanned: bool = False
    page_count: int | None = None
    slide_count: int | None = None
    sheet_count: int | None = None
    confidence_score: float | None = None
    warnings: list[str] = field(default_factory=list)
    metadata: dict[str, object] = field(default_factory=dict)
    ocr_engine: str | None = None

    @property
    def raw_text(self) -> str:
        return "\n\n".join(unit.content for unit in self.units)

    @property
    def normalized_text(self) -> str:
        return normalize_text(self.raw_text)


class BaseDocumentExtractor(ABC):
    extensions: frozenset[str]

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    @abstractmethod
    def extract(self, path: Path) -> ExtractionResult: ...


def normalize_text(value: str) -> str:
    lines = [
        re.sub(r"[ \t]+", " ", line).rstrip()
        for line in value.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    ]
    result: list[str] = []
    blank = False
    for line in lines:
        if line.strip():
            result.append(line.strip())
            blank = False
        elif result and not blank:
            result.append("")
            blank = True
    return "\n".join(result).strip()


def stable_hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def validate_office_archive(path: Path, settings: Settings) -> None:
    try:
        with zipfile.ZipFile(path) as archive:
            infos = archive.infolist()
            if len(infos) > settings.office_max_zip_entries:
                raise ExtractionError("OFFICE_TOO_MANY_ENTRIES", "File Office có quá nhiều entry.")
            total = sum(info.file_size for info in infos)
            if total > settings.office_max_uncompressed_mb * 1024 * 1024:
                raise ExtractionError(
                    "OFFICE_ZIP_BOMB", "Kích thước giải nén Office vượt giới hạn."
                )
            for info in infos:
                if info.compress_size and info.file_size / info.compress_size > 1_000:
                    raise ExtractionError("OFFICE_ZIP_BOMB", "Tỷ lệ nén Office không an toàn.")
    except zipfile.BadZipFile as exc:
        raise ExtractionError("OFFICE_CORRUPT", "File Office bị hỏng hoặc không hợp lệ.") from exc

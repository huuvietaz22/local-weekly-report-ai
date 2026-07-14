import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from PIL import Image
from pypdf import PdfReader

from app.config import Settings


class ExtractionError(Exception):
    def __init__(self, code: str, message: str) -> None:
        self.code = code
        super().__init__(message)


@dataclass(frozen=True)
class ExtractedUnit:
    content: str
    source_type: str
    page_number: int | None = None


@dataclass(frozen=True)
class ExtractionResult:
    units: list[ExtractedUnit]
    method: str
    page_count: int | None = None
    is_scanned: bool = False
    ocr_engine: str | None = None


def normalize_text(value: str) -> str:
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in value.replace("\r", "").split("\n")]
    return "\n".join(line for line in lines if line).strip()


def tesseract_available() -> bool:
    try:
        result = subprocess.run(
            ["tesseract", "--version"], capture_output=True, check=False, timeout=10
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0


def extract_file(path: Path, extension: str, settings: Settings) -> ExtractionResult:
    suffix = extension.lower().lstrip(".")
    if suffix in {"txt", "md", "csv"}:
        raw = path.read_bytes()
        try:
            content = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            content = raw.decode("cp1258", errors="replace")
        return ExtractionResult([ExtractedUnit(content, "text")], "plain_text")
    if suffix == "pdf":
        reader = PdfReader(path)
        if reader.is_encrypted:
            raise ExtractionError("PDF_ENCRYPTED", "Không thể xử lý file PDF được mã hóa.")
        units = [
            ExtractedUnit(page.extract_text() or "", "page", index)
            for index, page in enumerate(reader.pages, start=1)
        ]
        if not normalize_text("\n".join(unit.content for unit in units)):
            raise ExtractionError(
                "OCR_REQUIRED", "PDF không có lớp văn bản; OCR PDF scan sẽ được bổ sung ở 4B."
            )
        return ExtractionResult(units, "pypdf", len(reader.pages))
    if suffix in {"png", "jpg", "jpeg"}:
        if not settings.ocr_enabled:
            raise ExtractionError("OCR_DISABLED", "OCR đang bị tắt trong cấu hình.")
        if not tesseract_available():
            raise ExtractionError("OCR_UNAVAILABLE", "Tesseract OCR không khả dụng.")
        with Image.open(path) as image:
            if image.width * image.height > settings.ocr_max_image_pixels:
                raise ExtractionError("IMAGE_TOO_LARGE", "Ảnh vượt giới hạn số điểm ảnh OCR.")
            image.verify()
        try:
            result = subprocess.run(
                ["tesseract", str(path), "stdout", "-l", settings.ocr_languages],
                capture_output=True,
                check=False,
                timeout=settings.ocr_timeout_seconds,
            )
        except subprocess.TimeoutExpired as exc:
            raise ExtractionError("OCR_TIMEOUT", "Tesseract OCR đã hết thời gian xử lý.") from exc
        if result.returncode != 0:
            raise ExtractionError("OCR_FAILED", "Tesseract OCR không thể xử lý ảnh.")
        return ExtractionResult(
            [ExtractedUnit(result.stdout.decode("utf-8", errors="replace"), "image")],
            "tesseract",
            page_count=1,
            is_scanned=True,
            ocr_engine="tesseract",
        )
    raise ExtractionError("FORMAT_NOT_SUPPORTED", "Định dạng này sẽ được hỗ trợ ở 4B.")


def chunk_units(
    units: list[ExtractedUnit], chunk_size: int, overlap: int
) -> list[tuple[str, ExtractedUnit]]:
    if chunk_size < 1 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Cấu hình chunk không hợp lệ.")
    chunks: list[tuple[str, ExtractedUnit]] = []
    for unit in units:
        text = normalize_text(unit.content)
        start = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            if end < len(text):
                boundary = text.rfind(" ", start, end)
                if boundary > start:
                    end = boundary
            content = text[start:end].strip()
            if content:
                chunks.append((content, unit))
            if end >= len(text):
                break
            start = max(end - overlap, start + 1)
    return chunks

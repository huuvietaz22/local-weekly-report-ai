from pathlib import Path

from app.config import Settings
from app.extractors.base import BaseDocumentExtractor, ExtractionError, ExtractionResult
from app.extractors.docx import DocxExtractor
from app.extractors.image import ImageOcrExtractor
from app.extractors.pdf import PdfExtractor
from app.extractors.pptx import PptxExtractor
from app.extractors.text import CsvExtractor, MarkdownExtractor, TextExtractor
from app.extractors.xlsx import XlsxExtractor


class ExtractorRegistry:
    def __init__(self, settings: Settings) -> None:
        extractors: list[BaseDocumentExtractor] = [
            PdfExtractor(settings),
            DocxExtractor(settings),
            XlsxExtractor(settings),
            PptxExtractor(settings),
            TextExtractor(settings),
            MarkdownExtractor(settings),
            CsvExtractor(settings),
            ImageOcrExtractor(settings),
        ]
        self._extractors = {
            extension: extractor for extractor in extractors for extension in extractor.extensions
        }

    def extract(self, path: Path, extension: str) -> ExtractionResult:
        extractor = self._extractors.get(extension.lower().lstrip("."))
        if extractor is None:
            raise ExtractionError("FORMAT_NOT_SUPPORTED", "Định dạng tài liệu không được hỗ trợ.")
        return extractor.extract(path)

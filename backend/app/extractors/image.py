from pathlib import Path

from app.extractors.base import BaseDocumentExtractor, ExtractionError, ExtractionResult, SourceUnit
from app.extractors.ocr import ocr_image, open_safe_image


class ImageOcrExtractor(BaseDocumentExtractor):
    extensions = frozenset({"png", "jpg", "jpeg"})

    def extract(self, path: Path) -> ExtractionResult:
        if not self.settings.ocr_enabled:
            raise ExtractionError("OCR_DISABLED", "OCR đang bị tắt trong cấu hình.")
        image = open_safe_image(path, self.settings.ocr_max_image_pixels)
        try:
            content, confidence = ocr_image(
                image, self.settings.ocr_languages, self.settings.ocr_timeout_seconds
            )
        finally:
            image.close()
        return ExtractionResult(
            [SourceUnit(content, "image_ocr", metadata={"confidence": confidence})],
            "tesseract",
            is_scanned=True,
            page_count=1,
            confidence_score=confidence,
            ocr_engine="tesseract",
        )

from pathlib import Path

import fitz
from PIL import Image

from app.extractors.base import (
    BaseDocumentExtractor,
    ExtractionError,
    ExtractionResult,
    SourceUnit,
    normalize_text,
)
from app.extractors.ocr import ocr_image


def page_needs_ocr(text: str, image_count: int, minimum_characters: int) -> bool:
    return (
        sum(character.isalnum() for character in normalize_text(text)) < minimum_characters
        and image_count > 0
    )


class PdfExtractor(BaseDocumentExtractor):
    extensions = frozenset({"pdf"})

    def extract(self, path: Path) -> ExtractionResult:
        try:
            document = fitz.open(path)
        except Exception as exc:
            raise ExtractionError("PDF_CORRUPT", "PDF bị hỏng hoặc không hợp lệ.") from exc
        try:
            if document.needs_pass:
                raise ExtractionError("PDF_ENCRYPTED", "PDF yêu cầu mật khẩu.")
            if len(document) > self.settings.ocr_max_pages:
                raise ExtractionError("PDF_PAGE_LIMIT", "PDF vượt giới hạn số trang.")
            units, confidences, ocr_pages = [], [], 0
            for index, page in enumerate(document, start=1):
                text, images = page.get_text("text"), page.get_images(full=True)
                method, confidence = "text", None
                if page_needs_ocr(text, len(images), self.settings.pdf_scan_min_characters):
                    if not self.settings.ocr_enabled:
                        raise ExtractionError(
                            "OCR_DISABLED", "PDF có trang scan nhưng OCR đang tắt."
                        )
                    scale = self.settings.ocr_dpi / 72
                    pixmap = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
                    if pixmap.width * pixmap.height > self.settings.ocr_max_image_pixels:
                        raise ExtractionError(
                            "OCR_PIXEL_LIMIT", "Trang PDF vượt giới hạn điểm ảnh OCR."
                        )
                    image = Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)
                    try:
                        text, confidence = ocr_image(
                            image, self.settings.ocr_languages, self.settings.ocr_timeout_seconds
                        )
                    finally:
                        image.close()
                    method, ocr_pages = "ocr", ocr_pages + 1
                    if confidence is not None:
                        confidences.append(confidence)
                units.append(
                    SourceUnit(
                        text,
                        "pdf_page",
                        page_number=index,
                        metadata={
                            "method": method,
                            "width": round(page.rect.width, 2),
                            "height": round(page.rect.height, 2),
                            "image_count": len(images),
                            "confidence": confidence,
                        },
                    )
                )
            classification = (
                "text_pdf"
                if not ocr_pages
                else "scanned_pdf"
                if ocr_pages == len(document)
                else "mixed_pdf"
            )
            return ExtractionResult(
                units,
                classification,
                is_scanned=ocr_pages > 0,
                page_count=len(document),
                confidence_score=sum(confidences) / len(confidences) if confidences else None,
                metadata={"pdf_classification": classification, "ocr_page_count": ocr_pages},
                ocr_engine="tesseract" if ocr_pages else None,
            )
        finally:
            document.close()

from pathlib import Path

import pytesseract
from PIL import Image, ImageEnhance, ImageOps, UnidentifiedImageError
from pytesseract import Output

from app.extractors.base import ExtractionError


def ocr_image(image: Image.Image, languages: str, timeout: int) -> tuple[str, float | None]:
    prepared = ImageOps.exif_transpose(image).convert("L")
    prepared = ImageEnhance.Contrast(prepared).enhance(1.25)
    try:
        data = pytesseract.image_to_data(
            prepared, lang=languages, output_type=Output.DICT, timeout=timeout
        )
    except (pytesseract.TesseractError, RuntimeError) as exc:
        raise ExtractionError("OCR_FAILED", "Tesseract không thể xử lý hình ảnh.") from exc
    words = [text.strip() for text in data["text"] if text.strip()]
    confidences = [float(value) for value in data["conf"] if float(value) >= 0]
    confidence = sum(confidences) / len(confidences) if confidences else None
    return " ".join(words), confidence


def open_safe_image(path: Path, max_pixels: int) -> Image.Image:
    Image.MAX_IMAGE_PIXELS = max_pixels
    try:
        image = Image.open(path)
        image.load()
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError) as exc:
        raise ExtractionError("IMAGE_INVALID", "Hình ảnh không hợp lệ hoặc không an toàn.") from exc
    if image.width * image.height > max_pixels:
        image.close()
        raise ExtractionError("IMAGE_TOO_LARGE", "Hình ảnh vượt giới hạn số điểm ảnh.")
    return image

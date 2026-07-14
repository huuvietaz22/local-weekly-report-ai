from pathlib import Path

import fitz
from docx import Document
from openpyxl import Workbook
from PIL import Image, ImageDraw
from pptx import Presentation

from app.config import Settings
from app.extractors import ExtractorRegistry
from app.extractors.pdf import page_needs_ocr


def test_scan_detection_uses_text_and_images() -> None:
    assert page_needs_ocr("", 1, 40)
    assert not page_needs_ocr("Nội dung văn bản đầy đủ cho một trang PDF bình thường", 1, 20)
    assert not page_needs_ocr("", 0, 40)


def test_text_markdown_and_csv_extractors(tmp_path: Path) -> None:
    settings = Settings()
    registry = ExtractorRegistry(settings)
    text = tmp_path / "sample.txt"
    text.write_text("Báo cáo tiếng Việt", encoding="utf-8-sig")
    markdown = tmp_path / "sample.md"
    markdown.write_text("# Tiêu đề\nNội dung\n## Mục hai\n- Công việc", encoding="utf-8")
    csv_file = tmp_path / "sample.csv"
    csv_file.write_text("Mã;Tên\n1;Dự án", encoding="utf-8")
    assert registry.extract(text, "txt").units[0].source_type == "text_file"
    assert len(registry.extract(markdown, "md").units) == 2
    csv_result = registry.extract(csv_file, "csv")
    assert csv_result.metadata["delimiter"] == ";"
    assert csv_result.units[1].row_index == 2


def test_docx_xlsx_and_pptx_preserve_sources(tmp_path: Path) -> None:
    registry = ExtractorRegistry(Settings())
    docx_path = tmp_path / "sample.docx"
    document = Document()
    document.add_heading("Báo cáo", level=1)
    document.add_paragraph("Nội dung đoạn văn")
    table = document.add_table(rows=1, cols=2)
    table.cell(0, 0).text, table.cell(0, 1).text = "Mã", "Kết quả"
    document.save(str(docx_path))
    docx_result = registry.extract(docx_path, "docx")
    assert {unit.source_type for unit in docx_result.units} >= {
        "docx_paragraph",
        "docx_table",
    }

    xlsx_path = tmp_path / "sample.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Tiến độ"
    sheet.append(["Công việc", "Tiến độ"])
    sheet.append(["API", 100])
    workbook.save(xlsx_path)
    workbook.close()
    xlsx_result = registry.extract(xlsx_path, "xlsx")
    assert xlsx_result.sheet_count == 1
    assert xlsx_result.units[1].cell_range == "A2:B2"

    pptx_path = tmp_path / "sample.pptx"
    presentation = Presentation()
    slide = presentation.slides.add_slide(presentation.slide_layouts[1])
    slide.shapes.title.text = "Tổng kết"
    slide.placeholders[1].text = "Hoàn thành"
    presentation.save(str(pptx_path))
    pptx_result = registry.extract(pptx_path, "pptx")
    assert pptx_result.slide_count == 1
    assert all(unit.slide_number == 1 for unit in pptx_result.units)


def test_text_pdf_preserves_page_number(tmp_path: Path) -> None:
    pdf_path = tmp_path / "sample.pdf"
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), "Local weekly report extraction text content")
    document.save(pdf_path)
    document.close()
    result = ExtractorRegistry(Settings(pdf_scan_min_characters=10)).extract(pdf_path, "pdf")
    assert result.extraction_method == "text_pdf"
    assert result.units[0].source_type == "pdf_page"
    assert result.units[0].page_number == 1


def test_image_ocr_uses_local_tesseract(tmp_path: Path) -> None:
    image_path = tmp_path / "sample.png"
    image = Image.new("RGB", (800, 200), "white")
    ImageDraw.Draw(image).text((40, 70), "WEEKLY REPORT 2026", fill="black")
    image.save(image_path)
    image.close()
    result = ExtractorRegistry(Settings(ocr_languages="eng")).extract(image_path, "png")
    assert result.extraction_method == "tesseract"
    assert result.units[0].source_type == "image_ocr"

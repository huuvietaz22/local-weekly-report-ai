# Cơ sở dữ liệu

## Xử lý tài liệu 4A

- `processing_jobs`: trạng thái, bước, tiến trình 0–100, số lần thử và lỗi an toàn.
- `document_extractions`: duy nhất theo `document_version_id`, lưu raw/normalized text và hash.
- `document_chunks`: duy nhất theo `(extraction_id, chunk_index)`, giữ nguồn trang và metadata.

Migration: `20260714_04`, nối tiếp `20260714_03`; không sửa migration đã áp dụng.

# Cơ sở dữ liệu

## Xử lý tài liệu 4A

- `processing_jobs`: trạng thái, bước, tiến trình 0–100, số lần thử và lỗi an toàn.
- `document_extractions`: duy nhất theo `document_version_id`, lưu raw/normalized text và hash.
- `document_chunks`: duy nhất theo `(extraction_id, chunk_index)`, giữ nguồn trang và metadata.

Migration: `20260714_04`, nối tiếp `20260714_03`; không sửa migration đã áp dụng.

## Revision nội dung 4D

- `document_content_revisions`: liên kết document/version/extraction/chunk, lưu nội dung gốc,
  nội dung hiệu chỉnh, số revision, lý do, người/thời điểm sửa và revision nguồn khi khôi phục.
- Unique `(chunk_id, revision_number)` ngăn trùng số phiên bản; partial unique index bảo đảm
  tối đa một revision `is_current` cho mỗi chunk.
- `document_chunks.content` tiếp tục là bản trích xuất gốc, không bị ghi đè.

Migration mới: `20260714_05`, nối tiếp `20260714_04`. Đã upgrade thành công trên PostgreSQL
và xác nhận `20260714_05 (head)` ngày 15/07/2026; không xóa volume hoặc dữ liệu cũ.

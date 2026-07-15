# API

## Xử lý tài liệu 4A

- `POST /api/documents/{document_id}/versions/{version_id}/process`
- `POST /api/documents/{document_id}/versions/{version_id}/reprocess`
- `GET /api/processing-jobs/{job_id}`
- `GET /api/documents/{document_id}/versions/{version_id}/processing-status`
- `GET /api/documents/{document_id}/versions/{version_id}/content`
- `GET /api/documents/{document_id}/versions/{version_id}/chunks?page=1&page_size=20`

Process/reprocess yêu cầu `document_processing.run`; các API đọc yêu cầu
`document_processing.read` và tiếp tục kiểm tra quyền truy cập chính tài liệu để chống IDOR.

## Theo dõi và hiệu chỉnh nội dung 4C–4D

- `GET /api/processing-jobs` — phân trang, lọc trạng thái/loại job/tài liệu.
- `POST /api/processing-jobs/{job_id}/cancel` — chỉ hủy job đang chờ hoặc retry.
- `GET /api/documents/{document_id}/versions/{version_id}/content/search?q=...`
- `GET /api/documents/{document_id}/versions/{version_id}/chunks` — hỗ trợ lọc nguồn,
  trang, slide và sheet.
- `PATCH /api/documents/{document_id}/versions/{version_id}/chunks/{chunk_id}`
- `GET /api/documents/{document_id}/versions/{version_id}/chunks/{chunk_id}/revisions`
- `POST /api/documents/{document_id}/versions/{version_id}/chunks/{chunk_id}/restore/{revision_id}`
- `POST /api/documents/{document_id}/versions/{version_id}/chunks/{chunk_id}/restore-original`

PATCH nhận `content`, `expected_revision` và `revision_reason`. Nếu revision hiện tại đã đổi,
API trả `409` để tránh ghi đè chỉnh sửa đồng thời. Response chunk trả nội dung hiệu lực và
metadata nguồn, không làm thay đổi nội dung trích xuất gốc.

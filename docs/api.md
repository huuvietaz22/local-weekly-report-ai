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

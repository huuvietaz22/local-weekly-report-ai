# Local Weekly Report AI

## Xử lý tài liệu nền (Giai đoạn 4A–4B)

Docker Compose có service `worker` dùng RQ/Redis và chung volume `storage` với backend. Image
cài Tesseract cùng dữ liệu ngôn ngữ `vie+eng`. Pipeline cục bộ hỗ trợ TXT/Markdown/CSV,
DOCX, XLSX, PPTX, ảnh PNG/JPG/JPEG và PDF text/scan/hỗn hợp. PDF được đánh giá theo từng
trang; chỉ trang thiếu lớp text mới OCR. Metadata nguồn gồm trang, slide, sheet, vùng ô,
đoạn và bảng được giữ trong chunks để truy vết.

```powershell
docker compose run --rm backend alembic upgrade head
docker compose up -d --build backend worker frontend
docker compose logs worker --tail 100
```

Các giới hạn OCR/chunk/retry, ZIP Office, số sheet/hàng/cột/ô và CSV được cấu hình trong
`.env.example`. File Office được kiểm tra ZIP bomb; ảnh và PDF có giới hạn pixel/trang.
Không có dữ liệu nào được gửi lên cloud. Giai đoạn này không triển khai AI, embedding hay
tìm kiếm ngữ nghĩa.

Giai đoạn 4C–4D bổ sung polling trạng thái job, tìm kiếm từ khóa cục bộ trong chunks và lưu
lịch sử hiệu chỉnh mà không ghi đè bản trích xuất gốc. Sau khi Docker hoạt động, áp dụng
`20260714_05` bằng lệnh migration ở trên rồi chạy `seed-development` để đồng bộ permission.

Ứng dụng local-first để quản lý tài liệu công việc, timeline và tổng hợp báo cáo tuần. Repository hiện đang ở Giai đoạn 1: nền tảng FastAPI, Next.js, PostgreSQL/pgvector và Redis.

## Chạy bằng Docker

```powershell
Copy-Item .env.example .env
docker compose up -d --build
```

Mở `http://localhost:3000`. OpenAPI ở `http://localhost:8000/docs`; health API ở `http://localhost:8000/api/health`.

Không dùng mật khẩu mẫu của `.env.example` trong môi trường thật. Các module nghiệp vụ và hướng dẫn triển khai đầy đủ sẽ được bổ sung theo [kế hoạch](docs/implementation-plan.md).

## Tài khoản development

Sau khi Docker chạy migration và seed, môi trường `development` có tài khoản:

- Tên đăng nhập: `admin`
- Mật khẩu ban đầu: `Admin123!ChangeMe`

Tài khoản này **chỉ dùng cho development** và bắt buộc đổi mật khẩu ở lần đăng nhập đầu tiên. Production không chạy seed development; mọi mật khẩu cấu hình cho môi trường thật bắt buộc phải khác giá trị mẫu và được quản lý ngoài repository.

Các API xác thực và quản trị người dùng được mô tả tại [docs/api.md](docs/api.md).

Giai đoạn 2B bổ sung phòng ban, dự án, thành viên dự án và tags. Sau seed development có thêm:

- `editor` / `Editor123!ChangeMe`
- `viewer` / `Viewer123!ChangeMe`

Tất cả đều chỉ dùng trong development và bắt buộc đổi mật khẩu lần đầu.

```powershell
docker compose exec backend alembic upgrade head
docker compose exec backend seed-development
docker compose build backend
Set-Location frontend
npm run format
npm run lint
npm run typecheck
npm test
npm run build
```

## Giai đoạn 3 — Upload và quản lý tài liệu

File được lưu ngoài public tại `storage/documents/{year}/{month}/{document_id}/{version_id}/`. Backend kiểm tra extension, MIME/signature, giới hạn mặc định 50 MB/file và 10 file/lần, tính SHA-256 streaming, phát hiện checksum trùng và không ghi đè phiên bản cũ.

Hỗ trợ PDF, DOCX, XLSX, PPTX, TXT, Markdown, CSV, PNG, JPG/JPEG. Preview trực tiếp hỗ trợ PDF, ảnh và TXT. Giai đoạn này không OCR, embedding hoặc AI.

Cấu hình bằng `DOCUMENT_STORAGE_PATH`, `MAX_UPLOAD_SIZE_MB`, `MAX_UPLOAD_FILES` và `ALLOWED_DOCUMENT_EXTENSIONS` trong `.env`.

Xem [cấu trúc database](docs/database.md) và [danh sách API](docs/api.md).

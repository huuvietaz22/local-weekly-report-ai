# Local Weekly Report AI

Ứng dụng local-first để quản lý tài liệu công việc, timeline và tổng hợp báo cáo tuần. Repository hiện đang ở Giai đoạn 1: nền tảng FastAPI, Next.js, PostgreSQL/pgvector và Redis.

## Chạy bằng Docker

```powershell
Copy-Item .env.example .env
docker compose up -d --build
```

Mở `http://localhost:3000`. OpenAPI ở `http://localhost:8000/docs`; health API ở `http://localhost:8000/api/health`.

Không dùng mật khẩu mẫu của `.env.example` trong môi trường thật. Các module nghiệp vụ và hướng dẫn triển khai đầy đủ sẽ được bổ sung theo [kế hoạch](docs/implementation-plan.md).

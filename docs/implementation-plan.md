# Kế hoạch triển khai Local Weekly Report AI

## 1. Nguyên tắc và phạm vi

- Xây dựng theo hướng local-first; tài liệu và dữ liệu không tự động rời khỏi mạng nội bộ.
- Giao diện và tài liệu sử dụng tiếng Việt; mã nguồn, API và database dùng tên tiếng Anh.
- Mỗi giai đoạn chỉ được đánh dấu hoàn thành khi mã nguồn thật, validation, kiểm thử và tài liệu liên quan đã được kiểm chứng.
- OpenAI là tùy chọn và chỉ được gọi sau khi quản trị viên chủ động bật; hệ thống phải hoạt động khi không có AI.
- Giai đoạn 1 không triển khai module nghiệp vụ, authentication, worker hay migration nghiệp vụ.

## 2. Phụ thuộc giữa các giai đoạn

```mermaid
flowchart LR
  P1[Nền tảng] --> P2[Danh tính và dữ liệu lõi]
  P2 --> P3[Tài liệu và xử lý nền]
  P2 --> P4[Timeline]
  P3 --> P5[AI và tìm kiếm]
  P4 --> P6[Báo cáo tuần]
  P5 --> P6
  P6 --> P7[Export và phê duyệt]
  P2 --> P8[Vận hành và quản trị]
  P7 --> P9[Hoàn thiện và nghiệm thu]
  P8 --> P9
```

## 3. Các giai đoạn

### Giai đoạn 1 — Nền tảng chạy được

**Trạng thái:** Hoàn thành và đã kiểm chứng ngày 14/07/2026.

Phạm vi:

- Monorepo gồm `frontend`, `backend`, `infrastructure`, `scripts`, `storage`, `tests` và `docs`.
- FastAPI có liveness, readiness và kiểm tra kết nối PostgreSQL/Redis thật.
- Next.js, TypeScript và Tailwind CSS có trang tiếng Việt gọi API thật, thể hiện loading, success và error.
- PostgreSQL có pgvector, Redis, persistent volumes và health check.
- Docker Compose khởi động frontend, backend, PostgreSQL và Redis.
- `.env.example` chỉ chứa cấu hình development an toàn, không chứa secret thật.
- Unit/API test cho backend và component test cho frontend.

Tiêu chí hoàn thành:

- `docker compose config` hợp lệ.
- Formatter, lint, type check và test của hai ứng dụng đều đạt.
- `docker compose up -d --build` khởi động được bốn service và các health check đạt.
- Truy cập frontend tại `http://localhost:3000`; frontend hiển thị trạng thái lấy từ backend.
- `GET /api/health/live` trả HTTP 200; `GET /api/health` trả HTTP 200 khi PostgreSQL và Redis sẵn sàng, HTTP 503 nếu dependency lỗi.

### Giai đoạn 2 — Danh tính và dữ liệu lõi

Phạm vi: SQLAlchemy/Alembic, users, roles, permissions, departments, projects, đăng nhập local, session timeout, giới hạn đăng nhập sai, seed development và audit nền tảng.

Tiêu chí hoàn thành: migration tiến/lùi được; ba vai trò được kiểm tra tại API và UI; mật khẩu hash an toàn; test authentication/authorization và IDOR đạt.

#### Giai đoạn 2A — Authentication, users, roles và permissions

**Trạng thái:** Hoàn thành và đã kiểm chứng ngày 14/07/2026.

Phạm vi đã triển khai:

- Alembic và các bảng `users`, `roles`, `permissions`, `user_roles`, `role_permissions`, `auth_sessions`.
- Seed development idempotent cho Administrator, Editor, Viewer và tài khoản Administrator bắt buộc đổi mật khẩu lần đầu.
- Argon2, opaque session lưu dạng hash, cookie HttpOnly, CSRF, thời hạn session, giới hạn đăng nhập sai và khóa tạm thời.
- API đăng nhập/đăng xuất/tài khoản/đổi mật khẩu và quản trị người dùng có RBAC tại backend.
- Giao diện tiếng Việt cho đăng nhập, tài khoản, đổi mật khẩu và quản trị người dùng, gồm loading/empty/error/validation/thông báo kết quả.

Tiêu chí hoàn thành 2A:

- Migration chạy trên PostgreSQL hiện hữu mà không xóa volume hoặc dữ liệu.
- Seed chạy lặp lại an toàn và không chạy khi `APP_ENV` khác `development`.
- Các trường hợp xác thực/phân quyền bắt buộc đạt pytest; frontend đạt format, lint, type check, test và production build.
- Bốn container healthy; đăng nhập thật qua frontend proxy và API quản trị được kiểm chứng.

Phần còn lại của Giai đoạn 2 được tách thành 2B: departments, projects và audit log nền tảng.

#### Giai đoạn 2B — Phòng ban, dự án, thành viên và tags

**Trạng thái:** Đã triển khai và kiểm chứng các luồng chính ngày 14/07/2026; chưa đóng giai đoạn do test frontend theo từng màn hình, đo N+1 và diễn tập downgrade vẫn còn thiếu.

- Migration mới độc lập `20260714_02`, không sửa migration 2A.
- CRUD thật, tree/filter/pagination/soft delete cho phòng ban; validation vòng lặp và quan hệ đang sử dụng.
- CRUD/filter/soft delete dự án; thành viên có lịch sử tham gia và vai trò; tags nhiều-nhiều.
- RBAC backend kết hợp project membership để chống IDOR.
- Giao diện tiếng Việt dùng API thật cho danh sách/form/chi tiết phòng ban, dự án, thành viên và tags.
- Seed idempotent gồm 2 phòng ban, 2 dự án, 4 tags, Administrator, Editor và Viewer.

Audit log đầy đủ vẫn thuộc Giai đoạn 8; 2B giữ các trường `created_by`/`updated_by` để sẵn sàng tích hợp, không tạo mock audit.

Nhật ký xác minh 2B:

- Backend Ruff/mypy đạt; pytest 16/16 đạt. Frontend Prettier/ESLint/TypeScript đạt; Vitest 8/8 và Next.js build đạt.
- Migration PostgreSQL ở `20260714_02 (head)`; seed chạy lại idempotent thành công.
- Dữ liệu development: 3 users, 2 departments, 2 projects, 5 project members, 4 tags và 20 permissions.
- Docker Compose có PostgreSQL, Redis, backend và frontend healthy; OpenAPI và health API trả HTTP 200.
- Quá trình tích hợp đã phát hiện và sửa lazy-load async cùng thành viên seed trùng khi Editor đồng thời là project owner.

Nhật ký xác minh 2A:

- Backend: Ruff format/lint đạt, mypy đạt, pytest 11/11 đạt trong Docker test stage.
- Frontend: Prettier, ESLint, TypeScript đạt; Vitest 2/2 và Next.js production build đạt.
- `docker compose config --quiet` và `docker compose up -d --build` đạt; bốn container healthy, volume PostgreSQL/Redis hiện hữu được giữ nguyên.
- Alembic ở revision `20260714_01 (head)`; seed chạy lặp lại an toàn, có 3 role, 7 permission và 1 tài khoản development; password hash dùng Argon2.
- Đăng nhập thật bằng tài khoản development trả HTTP 200, role Administrator, `must_change_password=true`, cookie session/CSRF; response không chứa token.
- Frontend `/login` trả HTTP 200 và proxy health xác nhận PostgreSQL/Redis đều `ok`.
- Log backend/frontend không chứa password hoặc token trong phạm vi đã rà soát.

### Giai đoạn 3 — Quản lý và xử lý tài liệu

**Trạng thái ngày 14/07/2026:** Đã triển khai và kiểm chứng các luồng upload/quản lý tài liệu chính; chưa đóng hoàn toàn Giai đoạn 3 vì một số UI/test nâng cao còn thiếu. OCR, parser, queue xử lý và AI được loại khỏi lần này theo yêu cầu.

- Migration `20260714_03`; local storage bind mount ngoài public; SHA-256 streaming và version locking.
- API thật cho upload đơn/nhiều, filter, metadata, version, download/preview, soft delete/restore và archive.
- RBAC kết hợp permission, project/department membership và confidentiality; download/preview chống IDOR.
- UI tiếng Việt cho danh sách, kéo-thả/upload nhiều file, kết quả từng file và chi tiết/lịch sử version.
- Đã kiểm chứng: backend Ruff/mypy, 18/18 pytest; frontend Prettier/ESLint/TypeScript, 12/12 Vitest và Next build; PostgreSQL ở `20260714_03`; upload/download PDF thật có SHA-256 trùng khớp.
- Còn lại: form upload UI chưa nhập tags/source/ngày/mô tả; chưa có UI sửa metadata và quản trị document type; chưa có component test đầy đủ cho mọi trạng thái UI; chưa diễn tập downgrade trên bản sao DB; chưa có test ép lỗi rollback DB/storage và file 50 MB; progress chưa có phần trăm byte; audit log đầy đủ thuộc giai đoạn sau.

Phạm vi: upload/version/soft delete, lưu file local an toàn, SHA-256, hàng đợi Redis, worker, parser PDF/DOCX/XLSX/PPTX/text/image, OCR và tiến độ job.

Tiêu chí hoàn thành: định dạng và MIME được kiểm tra; không path traversal; xử lý lại/retry có giới hạn; nguồn trang/slide/sheet được lưu; test upload và pipeline đạt.

### Giai đoạn 4 — Timeline

#### Giai đoạn 4A — Nền tảng xử lý tài liệu bất đồng bộ

**Trạng thái ngày 14/07/2026:** Đã triển khai và kiểm chứng luồng tối thiểu.

- RQ worker kết nối Redis, dùng chung local storage với backend và retry hữu hạn.
- Migration `20260714_04` tạo `processing_jobs`, `document_extractions`, `document_chunks`.
- Pipeline có tiến trình thật, trích xuất TXT/Markdown/CSV, PDF text và OCR ảnh bằng
  Tesseract `vie+eng`; reprocess thay thế extraction/chunks trong transaction.
- API enqueue, trạng thái job, trạng thái version, nội dung và chunks có RBAC/IDOR.
- Đã kiểm chứng PostgreSQL ở một Alembic head, 20/20 pytest và Docker worker nhận job thật.
- 4B sẽ bổ sung extractor DOCX/XLSX/PPTX và OCR PDF scan; 4C sẽ bổ sung giao diện đầy đủ.

#### Giai đoạn 4B — Extractor đa định dạng và OCR PDF theo trang

**Trạng thái ngày 14/07/2026:** Đã triển khai backend và kiểm chứng bằng Docker test target.

- Registry extractor tách biệt cho PDF, DOCX, XLSX, PPTX, TXT, Markdown, CSV và ảnh.
- PDF phân loại text/scan/hỗn hợp theo từng trang, ưu tiên text layer và chỉ OCR trang cần thiết.
- DOCX giữ đoạn/heading/bảng/header/footer; XLSX giữ sheet, hàng và vùng ô; PPTX giữ slide,
  text shape, bảng và notes; Markdown giữ section; CSV tự nhận delimiter và encoding.
- Tesseract chạy cục bộ `vie+eng`; không dùng AI, cloud, embedding hoặc tìm kiếm ngữ nghĩa.
- Có giới hạn trang/pixel, Office ZIP entries/dung lượng giải nén, sheet/hàng/cột/ô và CSV;
  lỗi được chuẩn hóa, không trả stack trace hay đường dẫn storage.
- Worker hiện báo các bước phát hiện loại file, mở file, trích xuất, chuẩn hóa, chia chunk và lưu;
  reprocess chỉ thay extraction/chunks cũ trong transaction sau khi trích xuất thành công.
- API chunks trả metadata nguồn trang/slide/sheet/cell/paragraph/table. Không cần migration mới:
  schema `20260714_04` của 4A đã có các cột này.
- Đã kiểm chứng target test: Ruff format/lint, mypy strict và 25/25 pytest đạt, gồm fixture thật
  cho PDF text, DOCX, XLSX, PPTX, TXT/Markdown/CSV và OCR ảnh. Giao diện đầy đủ để theo dõi,
  xem nội dung/chunks và retry được giữ cho Giai đoạn 4C.

#### Giai đoạn 4C–4D — Theo dõi xử lý và hiệu chỉnh nội dung

**Trạng thái ngày 15/07/2026:** Đã triển khai và kiểm chứng phần lõi backend, frontend,
migration PostgreSQL và Docker Compose.

- Bổ sung danh sách và hủy processing job, polling trạng thái thật, tiến trình, bước hiện tại,
  số lần thử và lỗi đã chuẩn hóa.
- Bổ sung tìm kiếm từ khóa trong nội dung trích xuất, lọc chunk theo nguồn, chỉnh sửa nội dung
  theo optimistic revision, xem lịch sử, khôi phục revision và khôi phục bản trích xuất gốc.
- Migration `20260714_05` tạo `document_content_revisions`; nội dung gốc trong
  `document_chunks` không bị ghi đè và mỗi chunk chỉ có một revision hiện hành.
- Bổ sung permission riêng cho đọc/tìm kiếm/chỉnh sửa/khôi phục nội dung và hủy/retry job;
  mọi API chi tiết tiếp tục kiểm tra quyền tài liệu để chống IDOR.
- Trang chi tiết tài liệu dùng API thật để polling, xem/tìm kiếm chunks và chỉnh sửa nội dung;
  có cleanup timer khi rời trang, không dùng WebSocket, mock progress hay nội dung giả.
- Đã chạy Prettier, ESLint, TypeScript, frontend production build và 12/12 frontend test.
  Backend đạt Ruff format/lint, mypy strict và 26/26 pytest. PostgreSQL ở một Alembic head;
  postgres, Redis, backend, worker và frontend chạy ổn định bằng Docker Compose.

**Giới hạn còn lại:** hoàn thiện UI hủy job, phân trang, lịch sử/khôi phục revision; bổ sung
test component/E2E, kiểm thử tải lớn và giám sát job bị kẹt. Các API tương ứng đã có nhưng
chưa phải mọi thao tác đều được expose trên giao diện.

Phạm vi: CRUD, assignee/dependency/evidence, import CSV/XLSX, list/Kanban/calendar/Gantt, cảnh báo hạn và phân quyền.

Tiêu chí hoàn thành: validation ngày/trạng thái/tiến độ; import báo lỗi theo dòng; mọi màn hình dùng API thật và có loading/empty/error; test nghiệp vụ đạt.

### Giai đoạn 5 — AI Provider, tìm kiếm và trợ lý tài liệu

Phạm vi: chế độ không AI, Ollama, OpenAI opt-in, chunk/embedding, PostgreSQL FTS/pgvector, RAG có trích nguồn và phát hiện mâu thuẫn.

Tiêu chí hoàn thành: không gửi cloud khi chưa bật; secret không xuất hiện ở UI/log; structured output được backend validate; câu trả lời không đủ dữ liệu dùng thông báo bắt buộc; test provider và citation đạt.

### Giai đoạn 6 — Báo cáo tuần

Phạm vi: template, tạo báo cáo từ tài liệu/timeline, nguồn tham chiếu, editor, autosave, versioning, so sánh và workflow duyệt.

Tiêu chí hoàn thành: tuần thứ Hai–Chủ nhật theo Asia/Ho_Chi_Minh; mọi kết luận có nguồn; dữ liệu mâu thuẫn cần xác minh; không ghi đè phần người dùng sửa; test tạo/sửa/duyệt đạt.

### Giai đoạn 7 — Export

Phạm vi: DOCX, PDF, XLSX, HTML/in; job nền; template, font tiếng Việt, header/footer, bảng và nguồn.

Tiêu chí hoàn thành: file mở được và đúng nội dung; PDF tìm kiếm text; layout được kiểm tra; quyền tải file được kiểm tra tại API; test export đạt.

### Giai đoạn 8 — Vận hành và quản trị

Phạm vi: notification, scheduler, cấu hình, audit log đầy đủ, backup/restore, script Windows/Linux, profiles Ollama/MinIO, hardening và tài liệu vận hành.

Tiêu chí hoàn thành: scheduler chỉ tạo bản nháp; backup có checksum và không chứa secret rõ; restore có xác nhận/backup an toàn; kiểm thử Docker trên Windows và Ubuntu đạt.

### Giai đoạn 9 — Hoàn thiện và nghiệm thu

Phạm vi: dashboard, accessibility/responsive, security review, performance, E2E các luồng chính, tài liệu người dùng/quản trị và diễn tập cài mới.

Tiêu chí hoàn thành: toàn bộ 30 tiêu chí nghiệm thu trong `PROJECT_SPEC.md` có bằng chứng; không có lỗi console nghiêm trọng/API 500 trong E2E; README đủ cho máy sạch cài đặt.

## 4. Nhật ký xác minh Giai đoạn 1

Kết quả ngày 14/07/2026:

- Đã tạo monorepo và bốn service Docker: frontend, backend, PostgreSQL/pgvector, Redis.
- Backend: Ruff format đạt, Ruff lint đạt, mypy strict đạt, pytest 3/3 đạt trong Docker test stage.
- Frontend: Prettier đạt, ESLint đạt, TypeScript đạt, Vitest 2/2 đạt, Next.js production build đạt.
- `npm audit --audit-level=moderate`: 0 lỗ hổng sau khi nâng Next.js/Vitest và override PostCSS lên bản vá an toàn.
- `docker compose config --quiet`: đạt.
- `docker compose up -d --build`: đạt; PostgreSQL, Redis và backend healthy; frontend trả HTTP 200 và health proxy trả trạng thái `ok` cho PostgreSQL/Redis.
- Migration không áp dụng trong giai đoạn này vì chưa có bảng nghiệp vụ; Alembic bắt đầu ở Giai đoạn 2.
- Python không có trên host, nên kiểm tra backend được chạy trong image Python 3.12, đúng môi trường triển khai Docker.

Lỗi đã phát hiện và sửa:

- Chuẩn hóa biến `BACKEND_CORS_ORIGINS` thành JSON để Pydantic Settings đọc đúng trong container.
- Sửa kiểu trả về dependency để vượt mypy strict.
- Sửa pytest thu nhầm lifespan helper thành test.
- Bổ sung cleanup DOM giữa các component test.
- Nâng dependency có cảnh báo bảo mật và vá PostCSS transitive dependency.
- Bỏ qua file `next-env.d.ts` do Next.js tự sinh khỏi ESLint.

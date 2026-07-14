# Cơ sở dữ liệu

## Giai đoạn 2B

Migration `20260714_02` bổ sung các bảng mà không sửa hoặc xóa dữ liệu 2A:

```mermaid
erDiagram
  USERS ||--o{ DEPARTMENT_MEMBERS : participates
  DEPARTMENTS ||--o{ DEPARTMENT_MEMBERS : has
  DEPARTMENTS ||--o{ DEPARTMENTS : parent
  DEPARTMENTS ||--o{ PROJECTS : owns
  USERS ||--o{ PROJECTS : manages
  PROJECTS ||--o{ PROJECT_MEMBERS : has
  USERS ||--o{ PROJECT_MEMBERS : joins
  PROJECTS ||--o{ PROJECT_TAGS : tagged
  TAGS ||--o{ PROJECT_TAGS : assigned
```

- `departments`: cây tổ chức, trưởng phòng, thông tin liên hệ, trạng thái và soft delete.
- `department_members`: quan hệ nhiều-nhiều giữa người dùng và phòng ban.
- `projects`: phòng ban, owner, thời gian, priority, status, progress, budget và soft delete.
- `project_members`: vai trò dự án và lịch sử tham gia; unique theo project/user.
- `tags`: tên/slug duy nhất, màu `#RRGGBB` và soft delete.
- `project_tags`: quan hệ nhiều-nhiều giữa dự án và tags.

Migration:

```powershell
docker compose exec backend alembic upgrade head
docker compose exec backend alembic downgrade 20260714_01
```

## Giai đoạn 3

Migration `20260714_03` thêm `document_types`, `documents`, `document_versions` và `document_tags`. PostgreSQL chỉ lưu metadata và đường dẫn tương đối; file binary nằm trên local storage.

```mermaid
erDiagram
  DOCUMENT_TYPES ||--o{ DOCUMENTS : classifies
  DEPARTMENTS ||--o{ DOCUMENTS : contains
  PROJECTS ||--o{ DOCUMENTS : contains
  USERS ||--o{ DOCUMENTS : uploads
  DOCUMENTS ||--|{ DOCUMENT_VERSIONS : versions
  DOCUMENTS ||--o{ DOCUMENT_TAGS : tagged
  TAGS ||--o{ DOCUMENT_TAGS : assigned
```

Unique `(document_id, version_number)` chống trùng số phiên bản. Mỗi version lưu SHA-256, MIME, dung lượng, tên gốc và storage path tương đối. Soft delete không xóa file vật lý; archive là trạng thái độc lập.

Downgrade chỉ dùng khi đã sao lưu và chủ động muốn bỏ toàn bộ dữ liệu 2B.

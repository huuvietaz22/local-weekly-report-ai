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

Downgrade chỉ dùng khi đã sao lưu và chủ động muốn bỏ toàn bộ dữ liệu 2B.

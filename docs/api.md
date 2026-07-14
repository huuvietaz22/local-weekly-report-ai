# API xác thực và quản trị người dùng

Prefix: `/api`. FastAPI OpenAPI đầy đủ tại `/docs`.

## Xác thực

- `POST /auth/login`: đăng nhập, đặt cookie session HttpOnly và cookie CSRF; response chỉ chứa thông tin người dùng.
- `POST /auth/logout`: thu hồi session hiện tại; yêu cầu header `X-CSRF-Token`.
- `GET /auth/me`: lấy người dùng hiện tại.
- `POST /auth/change-password`: đổi mật khẩu; yêu cầu CSRF. Người dùng có `must_change_password=true` chỉ được dùng endpoint này và logout.

Sau 5 lần sai liên tiếp, tài khoản bị khóa tạm 15 phút theo cấu hình mặc định. Tài khoản bị quản trị viên khóa trả HTTP 423.

## Quản trị người dùng

Các endpoint sau yêu cầu permission `users:manage`, mặc định chỉ Administrator có quyền:

- `GET /users`, `POST /users`
- `PATCH /users/{user_id}`
- `POST /users/{user_id}/lock`, `POST /users/{user_id}/unlock`
- `GET /roles`

Request thay đổi dữ liệu phải gửi `X-CSRF-Token` khớp cookie `csrf_token`. Update dùng trường `version` để phát hiện ghi đè đồng thời.

## Error response

```json
{
  "error": {
    "code": "INVALID_CREDENTIALS",
    "message": "Tên đăng nhập hoặc mật khẩu không đúng.",
    "details": null
  }
}
```

API không trả password, password hash hoặc session token trong JSON và không ghi chúng vào log ứng dụng.

## Phòng ban

- `GET/POST /departments`, `GET/PATCH/DELETE /departments/{id}`
- `POST /departments/{id}/restore`, `GET /departments/tree`
- `GET /departments/{id}/members`, `GET /departments/{id}/projects`

Danh sách hỗ trợ pagination, search, trạng thái, parent, sorting, active-only và dữ liệu đã xóa cho Administrator.

## Dự án và thành viên

- `GET/POST /projects`, `GET/PATCH/DELETE /projects/{id}`, `POST /projects/{id}/restore`
- `GET/POST /projects/{id}/members`
- `PATCH/DELETE /projects/{id}/members/{member_id}`, `POST .../restore`
- `POST /projects/{id}/tags`, `DELETE /projects/{id}/tags/{tag_id}`

Người không phải Administrator chỉ thấy dự án mình là thành viên. Owner, project manager hoặc coordinator được cập nhật dự án và thành viên; chỉ Administrator được xóa/khôi phục.

## Tags

- `GET/POST /tags`, `GET/PATCH/DELETE /tags/{id}`, `POST /tags/{id}/restore`

Tên và slug duy nhất; slug được chuẩn hóa, màu dùng định dạng `#RRGGBB`.

## Permission 2B

## Tài liệu — Giai đoạn 3

- `GET /documents`, `POST /documents/upload`, `POST /documents/upload-multiple`
- `GET/PATCH/DELETE /documents/{id}`, `POST /documents/{id}/restore`
- `POST /documents/{id}/archive`, `POST /documents/{id}/unarchive`
- `GET/POST /documents/{id}/versions`, `GET /documents/{id}/versions/{version_id}`
- `GET .../download`, `GET .../preview`
- `GET/POST /document-types`, `PATCH/DELETE /document-types/{id}`, `POST .../restore`

API không trả `storage_path`/`stored_filename`. Download/preview kiểm tra quyền và trả Content-Disposition an toàn, `nosniff`, CSP sandbox. Permission mới gồm `documents.*` theo thao tác và `document_types.read/manage`; Editor chỉ thao tác trong dự án được phân công, Viewer chỉ đọc/download.

Administrator có toàn bộ quyền. Editor có quyền đọc phòng ban/tags, đọc dự án được phân công, tạo dự án và quản lý dự án khi là owner/manager/coordinator. Viewer chỉ đọc phòng ban, tags và dự án được phân công.

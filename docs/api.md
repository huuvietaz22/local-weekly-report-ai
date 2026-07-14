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

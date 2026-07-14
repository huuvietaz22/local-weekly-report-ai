\# AGENTS.md



\## Ngôn ngữ



\- Trao đổi và viết tài liệu bằng tiếng Việt.

\- Tên biến, hàm, class, database và API sử dụng tiếng Anh.

\- Giải thích rõ ràng, phù hợp với người mới phát triển phần mềm.



\## Tài liệu yêu cầu



Trước khi thực hiện bất kỳ nhiệm vụ nào, bắt buộc đọc:



\- `PROJECT\_SPEC.md`

\- `docs/implementation-plan.md` nếu file đã tồn tại.



`PROJECT\_SPEC.md` là tài liệu đặc tả chính của dự án.



\## Quy trình làm việc



1\. Kiểm tra Git status trước khi chỉnh sửa.

2\. Đọc yêu cầu liên quan trước khi code.

3\. Lập kế hoạch trước đối với nhiệm vụ lớn.

4\. Trực tiếp tạo hoặc sửa file, không chỉ đưa hướng dẫn.

5\. Không xóa file hiện có khi chưa kiểm tra.

6\. Không để API giả, nút giả hoặc TODO trong luồng chính.

7\. Không ghi mật khẩu, token hoặc API key vào repository.

8\. Chạy kiểm thử sau mỗi phần triển khai.

9\. Báo cáo chính xác lệnh đã chạy và kết quả.

10\. Không tuyên bố đã hoàn thành khi chưa kiểm chứng.



\## Công nghệ chính



\- Frontend: Next.js, TypeScript và Tailwind CSS.

\- Backend: FastAPI, Python và SQLAlchemy.

\- Database: PostgreSQL và pgvector.

\- Queue: Redis.

\- AI local: Ollama.

\- AI cloud tùy chọn: OpenAI.

\- Triển khai: Docker Compose.



\## Kiểm tra bắt buộc



Trước khi kết thúc một nhiệm vụ:



\- Chạy formatter.

\- Chạy lint.

\- Chạy type check.

\- Chạy test liên quan.

\- Kiểm tra migration nếu có thay đổi database.

\- Kiểm tra Docker nếu có thay đổi môi trường chạy.



\## Definition of Done



Một chức năng chỉ hoàn thành khi:



\- Backend thật đã được triển khai.

\- Frontend đã kết nối API thật.

\- Có validation.

\- Có xử lý loading, empty và error.

\- Có kiểm tra quyền nếu liên quan.

\- Có kiểm thử phù hợp.

\- Tài liệu liên quan đã được cập nhật.


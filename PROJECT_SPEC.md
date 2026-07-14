Bạn là một Senior Full-stack Software Architect, AI Engineer, DevOps Engineer và UX/UI Designer. Hãy local có tên:

# LOCAL WEEKLY REPORT AI

Ứng dụng được sử dụng để tiếp nhận tài liệu công việc, phân tích nội dung tài liệu, quản lý timeline và tự động tổng hợp báo cáo công việc theo tuần.

Đây là một dự án thực tế. Không chỉ đưa ra hướng dẫn, sơ đồ hoặc mã nguồn minh họa. Hãy trực tiếp tạo đầy đủ mã nguồn, cấu trúc thư mục, database, giao diện, API, chức năng AI, kiểm thử và tài liệu triển khai.

---

# 1. Mục tiêu hệ thống

Xây dựng một web app chạy hoàn toàn trên máy tính cá nhân hoặc máy chủ nội bộ.

Người dùng có thể:

1. Tải các tài liệu công việc lên hệ thống.
2. Khai báo hoặc nhập timeline công việc.
3. Trích xuất nội dung từ tài liệu.
4. Nhận diện ngày tháng, nhiệm vụ, kết quả, tiến độ, đơn vị thực hiện và người phụ trách.
5. Liên kết nội dung tài liệu với các công việc trong timeline.
6. Tự động tổng hợp báo cáo theo từng tuần.
7. Chỉnh sửa báo cáo trước khi xuất.
8. Xuất báo cáo sang Word, PDF và Excel.
9. Tìm kiếm lại toàn bộ tài liệu đã tải lên.
10. Hỏi đáp với AI dựa trên các tài liệu nội bộ.
11. Quản lý tài liệu, timeline, báo cáo, người dùng và lịch sử hoạt động.
12. Hoạt động được trong mạng LAN để nhiều máy tính cùng truy cập.

Ngôn ngữ mặc định của toàn bộ giao diện và tài liệu hướng dẫn là tiếng Việt.

Múi giờ mặc định:

Asia/Ho_Chi_Minh

Định dạng ngày:

DD/MM/YYYY

Tuần báo cáo mặc định:

Từ thứ Hai đến hết Chủ nhật.

---

# 2. Yêu cầu quan trọng

Hệ thống phải theo nguyên tắc local-first:

* Dữ liệu mặc định được lưu tại máy tính hoặc máy chủ nội bộ.
* Không tự động gửi tài liệu ra ngoài Internet.
* Chỉ được sử dụng dịch vụ AI bên ngoài khi quản trị viên chủ động bật trong phần cài đặt.
* Có thể hoạt động bằng AI local thông qua Ollama.
* Cho phép cấu hình OpenAI API như một lựa chọn tùy chọn.
* Nếu chưa cấu hình AI thì các chức năng quản lý tài liệu, timeline và báo cáo thủ công vẫn phải hoạt động.

Không sử dụng dữ liệu mẫu giả thay cho chức năng thật.

Không để lại các nút không hoạt động.

Không để TODO, mock API, placeholder hoặc trang giao diện trống trong phiên bản hoàn thành.

Không xóa dữ liệu hoặc file đang có trong repository nếu chưa kiểm tra.

Nếu repository đang trống, hãy khởi tạo toàn bộ dự án mới.

Nếu repository đã có mã nguồn, hãy phân tích và tận dụng phần phù hợp trước khi thay đổi.

---

# 3. Công nghệ đề xuất

Sử dụng kiến trúc tách frontend và backend.

## Frontend

* Next.js.
* TypeScript.
* Tailwind CSS.
* shadcn/ui hoặc bộ component tương đương.
* React Hook Form.
* Zod.
* TanStack Query.
* Recharts cho biểu đồ.
* Trình soạn thảo báo cáo dạng rich text.
* Giao diện responsive.
* Hỗ trợ dark mode và light mode.

## Backend

* Python.
* FastAPI.
* SQLAlchemy.
* Alembic migration.
* Pydantic.
* Background worker sử dụng Celery hoặc RQ.
* Redis phục vụ hàng đợi xử lý.
* Scheduler để tự động tạo báo cáo theo lịch.

## Database

* PostgreSQL.
* pgvector để lưu embedding và tìm kiếm ngữ nghĩa.
* PostgreSQL Full Text Search cho tìm kiếm từ khóa.

## Lưu file

Mặc định lưu file trong thư mục local có cấu trúc rõ ràng.

Có thể cấu hình MinIO làm tùy chọn.

## AI

Tạo một lớp AI Provider dùng chung, hỗ trợ:

1. Ollama chạy local.
2. OpenAI API.
3. Chế độ không dùng AI.
4. Khả năng thêm provider khác sau này.

Không viết logic AI phụ thuộc trực tiếp vào một nhà cung cấp duy nhất.

## Triển khai

* Docker Compose.
* Có thể chạy trên Windows 10/11.
* Có thể chạy trên Ubuntu.
* Có script cài đặt cho PowerShell.
* Có script cài đặt cho Bash.
* Có thể chạy development không cần Docker.
* Có file `.env.example`.

Hãy sử dụng phiên bản ổn định, tương thích và được hỗ trợ của các thư viện.

---

# 4. Kiến trúc hệ thống

Thiết kế các thành phần:

1. Frontend Web Application.
2. Backend REST API.
3. PostgreSQL Database.
4. Redis Queue.
5. Background Worker.
6. Scheduler.
7. Document Processing Service.
8. OCR Service.
9. AI Provider Service.
10. Report Generation Service.
11. Export Service.
12. Local File Storage.
13. Authentication and Authorization Service.
14. Audit Logging Service.
15. Backup and Restore Service.

Tạo tài liệu kiến trúc trong:

`docs/architecture.md`

Tài liệu phải có:

* Sơ đồ kiến trúc Mermaid.
* Luồng tải tài liệu.
* Luồng xử lý OCR.
* Luồng tạo báo cáo tuần.
* Luồng hỏi đáp tài liệu.
* Luồng export báo cáo.
* Luồng phân quyền.
* Mô hình dữ liệu tổng quan.
* Các quyết định kỹ thuật và lý do lựa chọn.

---

# 5. Chức năng đăng nhập và phân quyền

Tạo hệ thống đăng nhập local.

Các vai trò:

## Administrator

* Quản lý toàn bộ hệ thống.
* Quản lý tài khoản.
* Quản lý phòng ban.
* Quản lý dự án.
* Quản lý cấu hình AI.
* Quản lý mẫu báo cáo.
* Sao lưu và khôi phục dữ liệu.
* Xem audit log.

## Editor

* Tải tài liệu.
* Tạo và cập nhật timeline.
* Tạo báo cáo.
* Chỉnh sửa báo cáo.
* Xuất báo cáo.
* Sử dụng trợ lý hỏi đáp.

## Viewer

* Xem tài liệu được cấp quyền.
* Xem timeline.
* Xem và tải báo cáo.
* Không được xóa hoặc thay đổi dữ liệu.

Yêu cầu bảo mật:

* Mật khẩu phải được hash an toàn.
* Có đổi mật khẩu.
* Có đăng xuất.
* Có khóa tài khoản.
* Có giới hạn số lần đăng nhập sai.
* Có session timeout.
* Có kiểm tra quyền ở cả frontend và backend.
* Không chỉ ẩn nút trên giao diện mà phải kiểm tra quyền tại API.
* Tài khoản mặc định phải bắt buộc đổi mật khẩu sau lần đăng nhập đầu tiên.

---

# 6. Quản lý phòng ban và dự án

Tạo chức năng quản lý:

* Phòng ban.
* Đơn vị.
* Nhóm công việc.
* Dự án.
* Người phụ trách.
* Thành viên tham gia.
* Thời gian bắt đầu.
* Thời gian kết thúc.
* Trạng thái.
* Mức độ ưu tiên.
* Mô tả.
* Tags.

Một tài liệu, timeline hoặc báo cáo có thể được liên kết với:

* Một phòng ban.
* Một dự án.
* Nhiều công việc.
* Nhiều tags.
* Một hoặc nhiều người phụ trách.

---

# 7. Quản lý tài liệu

Hệ thống phải hỗ trợ tải lên:

* PDF.
* DOCX.
* XLSX.
* PPTX.
* TXT.
* Markdown.
* CSV.
* PNG.
* JPG.
* JPEG.

Mỗi tài liệu có các thông tin:

* Tên tài liệu.
* Tên file gốc.
* Loại file.
* Kích thước file.
* Ngày tài liệu.
* Ngày tải lên.
* Người tải lên.
* Phòng ban.
* Dự án.
* Loại tài liệu.
* Nguồn tài liệu.
* Mức độ bảo mật.
* Tags.
* Mô tả.
* Trạng thái xử lý.
* Phiên bản tài liệu.
* Mã SHA-256.
* Đường dẫn lưu file.
* Nội dung đã trích xuất.
* Kết quả OCR.
* Lỗi xử lý nếu có.

Các chức năng:

1. Kéo thả nhiều file cùng lúc.
2. Hiển thị tiến trình tải lên.
3. Tạm dừng hoặc hủy tải nếu có thể.
4. Kiểm tra định dạng file.
5. Giới hạn dung lượng cấu hình được.
6. Chống trùng file bằng SHA-256.
7. Cho phép người dùng vẫn tải phiên bản mới của tài liệu.
8. Xem trước PDF và hình ảnh.
9. Xem nội dung đã trích xuất.
10. Cho phép chỉnh sửa nội dung trích xuất nếu OCR sai.
11. Tải file gốc.
12. Xóa mềm tài liệu.
13. Khôi phục tài liệu đã xóa.
14. Xóa vĩnh viễn chỉ dành cho Administrator.
15. Tìm kiếm, lọc và sắp xếp.
16. Lọc theo thời gian, dự án, phòng ban, loại file, người tải lên và trạng thái.
17. Hiển thị lỗi xử lý rõ ràng.
18. Cho phép chạy xử lý lại tài liệu.
19. Hỗ trợ upload tài liệu vào một công việc cụ thể trong timeline.
20. Có chế độ nhập tài liệu từ một thư mục được theo dõi trên máy chủ.

---

# 8. Trích xuất nội dung tài liệu

Xây dựng Document Processing Pipeline.

## PDF

* Trích xuất văn bản từ PDF có text.
* Phát hiện PDF scan.
* Nếu là PDF scan thì chạy OCR.
* Giữ lại số trang.
* Ghi nguồn cho từng đoạn theo số trang.

## DOCX

* Trích xuất tiêu đề.
* Đoạn văn.
* Bảng biểu.
* Danh sách.
* Header và footer khi cần.
* Ghi lại vị trí tương đối của nội dung.

## XLSX

* Đọc từng sheet.
* Đọc ô, hàng và cột.
* Nhận diện bảng dữ liệu.
* Cho phép chọn sheet cần phân tích.
* Ghi nguồn theo tên sheet và vùng ô.

## PPTX

* Đọc tiêu đề slide.
* Nội dung slide.
* Speaker notes nếu có.
* Ghi nguồn theo số slide.

## Hình ảnh

* OCR tiếng Việt và tiếng Anh.
* Lưu nội dung OCR.
* Cho phép người dùng sửa thủ công.

## CSV, TXT và Markdown

* Đọc đúng encoding.
* Hỗ trợ UTF-8.
* Xử lý lỗi font tiếng Việt.

Mỗi đoạn trích xuất phải lưu:

* Document ID.
* Version ID.
* Nội dung.
* Số trang, slide, sheet hoặc vùng ô.
* Chunk index.
* Token hoặc độ dài.
* Embedding.
* Metadata.
* Thời gian xử lý.

---

# 9. Quản lý timeline

Tạo module Timeline hoàn chỉnh.

Timeline có thể được tạo bằng:

1. Nhập thủ công.
2. Import Excel.
3. Import CSV.
4. Trích xuất từ tài liệu.
5. Sao chép từ tuần trước.
6. Tạo từ mẫu.
7. Nhập nhiều công việc cùng lúc.

Mỗi công việc trong timeline gồm:

* Mã công việc.
* Tiêu đề.
* Mô tả.
* Dự án.
* Phòng ban.
* Người phụ trách.
* Người phối hợp.
* Ngày bắt đầu.
* Hạn hoàn thành.
* Ngày hoàn thành thực tế.
* Mức độ ưu tiên.
* Trạng thái.
* Phần trăm tiến độ.
* Kết quả mong đợi.
* Kết quả thực tế.
* Khó khăn.
* Kiến nghị.
* Công việc phụ thuộc.
* Tags.
* Tài liệu minh chứng.
* Ghi chú.
* Lý do chậm tiến độ.
* Thời gian cập nhật cuối.

Các trạng thái:

* Chưa bắt đầu.
* Đang thực hiện.
* Chờ xử lý.
* Chờ phê duyệt.
* Hoàn thành.
* Hoàn thành trễ.
* Tạm dừng.
* Quá hạn.
* Hủy.

Các chế độ hiển thị:

* Danh sách.
* Bảng Kanban.
* Calendar.
* Gantt chart.
* Theo tuần.
* Theo tháng.
* Theo dự án.
* Theo phòng ban.
* Theo người phụ trách.

Có cảnh báo:

* Công việc sắp đến hạn.
* Công việc quá hạn.
* Công việc chưa có tài liệu minh chứng.
* Công việc hoàn thành nhưng chưa có kết quả.
* Công việc có dữ liệu mâu thuẫn.
* Công việc không được cập nhật trong nhiều ngày.

---

# 10. Tự động liên kết tài liệu với timeline

Khi tài liệu được tải lên, hệ thống phải:

1. Trích xuất nội dung.
2. Phát hiện tên công việc.
3. Phát hiện mã công việc.
4. Phát hiện ngày tháng.
5. Phát hiện người hoặc đơn vị thực hiện.
6. Phát hiện kết quả công việc.
7. Phát hiện trạng thái và tiến độ.
8. Đề xuất công việc timeline liên quan.
9. Hiển thị độ tin cậy.
10. Cho phép người dùng xác nhận hoặc từ chối liên kết.

Không tự động ghi đè timeline khi chưa được người dùng xác nhận.

Nếu AI không chắc chắn, phải đánh dấu:

“Cần người dùng kiểm tra”.

---

# 11. Tổng hợp báo cáo tuần

Tạo module Weekly Report.

Người dùng chọn:

* Tuần báo cáo.
* Phòng ban.
* Dự án.
* Người phụ trách.
* Mẫu báo cáo.
* Các tài liệu được sử dụng.
* Các công việc timeline được sử dụng.
* AI Provider.
* Mức độ chi tiết.

Hệ thống tự động thu thập dữ liệu trong khoảng thời gian của tuần.

Báo cáo mặc định gồm:

## 1. Thông tin chung

* Tên đơn vị.
* Tên dự án hoặc nhóm công việc.
* Tuần báo cáo.
* Người lập báo cáo.
* Ngày lập báo cáo.

## 2. Tóm tắt điều hành

* Các kết quả nổi bật.
* Mức độ hoàn thành chung.
* Các vấn đề cần chú ý.
* Các quyết định cần xin ý kiến.

## 3. Kết quả công việc trong tuần

Bảng gồm:

* STT.
* Nội dung công việc.
* Người hoặc đơn vị thực hiện.
* Thời hạn.
* Kết quả thực hiện.
* Tiến độ.
* Trạng thái.
* Tài liệu minh chứng.
* Ghi chú.

## 4. Công việc đã hoàn thành

Liệt kê công việc hoàn thành trong tuần.

## 5. Công việc đang thực hiện

Liệt kê công việc đang thực hiện và phần trăm tiến độ.

## 6. Công việc chậm hoặc quá hạn

* Công việc.
* Hạn hoàn thành.
* Số ngày chậm.
* Nguyên nhân.
* Đơn vị phụ trách.
* Phương án xử lý.

## 7. Khó khăn và vướng mắc

Tổng hợp từ tài liệu và timeline.

## 8. Kiến nghị và đề xuất

Chỉ đưa ra kiến nghị có căn cứ từ dữ liệu hoặc được người dùng nhập.

Không tự bịa ra đề xuất.

## 9. Kế hoạch tuần tiếp theo

Lấy từ timeline của tuần kế tiếp.

## 10. Các mốc quan trọng sắp tới

Liệt kê deadline, cuộc họp, nhiệm vụ và sự kiện sắp diễn ra.

## 11. Phụ lục và nguồn tham chiếu

Liệt kê tài liệu đã được sử dụng để tạo báo cáo.

Mỗi nội dung AI tổng hợp phải có nguồn tham chiếu, ví dụ:

* Tên tài liệu.
* Trang PDF.
* Slide PowerPoint.
* Sheet Excel.
* Vùng ô Excel.
* Đoạn nội dung gốc.
* Công việc timeline liên quan.

Người dùng phải có thể bấm vào nguồn để mở tài liệu hoặc xem đoạn trích dẫn.

---

# 12. Quy tắc chống AI bịa thông tin

Đây là yêu cầu bắt buộc.

AI chỉ được sử dụng thông tin có trong:

* Tài liệu được chọn.
* Timeline được chọn.
* Dữ liệu người dùng đã nhập.
* Metadata hệ thống.

Nếu không có dữ liệu, AI phải ghi rõ:

“Chưa có đủ dữ liệu để kết luận.”

Không được tự tạo:

* Số liệu.
* Ngày tháng.
* Tên người.
* Tên cơ quan.
* Kết quả công việc.
* Tỷ lệ hoàn thành.
* Nguyên nhân.
* Kiến nghị.

Mọi kết luận quan trọng phải có nguồn.

Nếu hai tài liệu có thông tin mâu thuẫn:

* Không tự chọn một thông tin.
* Hiển thị cả hai nguồn.
* Đánh dấu “Thông tin cần xác minh”.
* Cho phép người dùng chọn thông tin đúng.

Đầu ra AI nội bộ nên sử dụng structured output theo JSON schema và được backend kiểm tra trước khi lưu.

Tạo cơ chế validate:

* Công việc được nhắc đến có tồn tại không.
* Tài liệu nguồn có tồn tại không.
* Trang, sheet hoặc slide nguồn có hợp lệ không.
* Ngày tháng có nằm trong tuần báo cáo không.
* Tỷ lệ tiến độ có nằm từ 0 đến 100 không.
* Trạng thái có thuộc danh sách cho phép không.

---

# 13. Trình soạn thảo báo cáo

Sau khi tạo báo cáo, người dùng được chuyển đến trang chỉnh sửa.

Yêu cầu:

* Rich text editor.
* Tiêu đề và heading.
* In đậm, in nghiêng.
* Danh sách.
* Bảng.
* Căn lề.
* Chèn ảnh.
* Chèn biểu đồ.
* Chèn nguồn tài liệu.
* Thêm, xóa và sắp xếp các phần.
* Undo và redo.
* Tự động lưu.
* Hiển thị trạng thái đã lưu.
* Lưu phiên bản báo cáo.
* So sánh hai phiên bản.
* Khôi phục phiên bản cũ.
* Nhận xét và ghi chú.
* Trạng thái bản nháp.
* Trạng thái chờ duyệt.
* Trạng thái đã duyệt.
* Khóa chỉnh sửa sau khi duyệt.
* Cho phép Administrator mở khóa.

Có nút:

* Tạo lại toàn bộ báo cáo.
* Tạo lại một phần báo cáo.
* Viết ngắn gọn hơn.
* Viết chi tiết hơn.
* Chuyển sang văn phong hành chính.
* Kiểm tra lỗi chính tả.
* Kiểm tra số liệu.
* Kiểm tra nguồn.
* So sánh với timeline.
* Tìm công việc bị bỏ sót.

Không được làm mất nội dung người dùng đã chỉnh sửa khi chạy lại AI.

---

# 14. Mẫu báo cáo

Tạo module quản lý Report Template.

Cho phép:

* Tạo mẫu mới.
* Sửa mẫu.
* Sao chép mẫu.
* Xóa mẫu.
* Đặt mẫu mặc định.
* Kéo thả sắp xếp các phần.
* Chọn trường dữ liệu.
* Chọn kiểu bảng.
* Chọn logo.
* Chọn header và footer.
* Chọn font chữ.
* Chọn khổ giấy.
* Chọn lề trang.
* Đánh số trang.
* Cấu hình người ký.
* Cấu hình nơi nhận.
* Cấu hình cách ghi ngày tháng.

Tạo sẵn các mẫu:

1. Báo cáo công việc tuần.
2. Báo cáo tiến độ dự án.
3. Báo cáo theo phòng ban.
4. Báo cáo công việc cá nhân.
5. Báo cáo tổng hợp lãnh đạo.
6. Báo cáo hành chính ngắn gọn.

---

# 15. Xuất báo cáo

Hỗ trợ xuất:

* DOCX.
* PDF.
* XLSX.
* HTML.
* In trực tiếp.

Bản DOCX phải:

* Giữ đúng bảng biểu.
* Có heading.
* Có mục lục khi được bật.
* Có header và footer.
* Có logo.
* Có số trang.
* Có ngày lập.
* Có chữ ký hoặc vị trí ký.
* Có danh sách nguồn tài liệu.

Bản PDF phải:

* Hiển thị đúng tiếng Việt.
* Không lỗi font.
* Không vỡ bảng.
* Có số trang.
* Có thể tìm kiếm text.
* Có liên kết nguồn khi phù hợp.

Bản Excel phải có các sheet:

* Tổng quan.
* Kết quả trong tuần.
* Công việc hoàn thành.
* Công việc đang thực hiện.
* Công việc quá hạn.
* Kế hoạch tuần tới.
* Danh sách nguồn.

Tên file xuất nên có dạng:

`Bao-cao-tuan_YYYY-MM-DD_den_YYYY-MM-DD_Ten-don-vi`

---

# 16. Hỏi đáp tài liệu bằng AI

Tạo trang “Trợ lý tài liệu”.

Người dùng có thể:

* Chọn một hoặc nhiều tài liệu.
* Chọn dự án.
* Chọn phòng ban.
* Chọn khoảng thời gian.
* Đặt câu hỏi bằng tiếng Việt.
* Xem câu trả lời kèm nguồn.
* Mở trực tiếp trang, slide hoặc sheet chứa nguồn.
* Lưu câu trả lời thành ghi chú.
* Chèn câu trả lời vào báo cáo.
* Xuất lịch sử hội thoại.

Ví dụ câu hỏi:

* Tuần này đã hoàn thành những công việc nào?
* Công việc nào đang chậm tiến độ?
* Tài liệu nào đề cập đến nhiệm vụ X?
* Đơn vị nào đang phụ trách nhiệm vụ Y?
* Có những deadline nào trong tháng này?
* So sánh kế hoạch với kết quả thực tế.
* Tóm tắt nội dung các tài liệu vừa tải lên.
* Tìm các thông tin mâu thuẫn giữa tài liệu.

AI phải trả lời dựa trên dữ liệu được truy xuất, không trả lời theo kiến thức bên ngoài khi đang ở chế độ hỏi đáp tài liệu.

---

# 17. Dashboard

Tạo dashboard trực quan gồm:

* Số tài liệu đã tải lên.
* Tài liệu đang xử lý.
* Tài liệu xử lý lỗi.
* Công việc trong tuần.
* Công việc hoàn thành.
* Công việc đang thực hiện.
* Công việc quá hạn.
* Tỷ lệ hoàn thành.
* Báo cáo đã tạo.
* Báo cáo chờ duyệt.
* Deadline sắp tới.
* Hoạt động gần đây.

Biểu đồ:

* Tiến độ theo tuần.
* Số công việc theo trạng thái.
* Công việc theo phòng ban.
* Công việc theo dự án.
* Tỷ lệ đúng hạn và trễ hạn.
* Số tài liệu theo loại.
* Xu hướng hoàn thành công việc.
* Khối lượng công việc theo người phụ trách.

Có bộ lọc:

* Khoảng thời gian.
* Dự án.
* Phòng ban.
* Người phụ trách.
* Trạng thái.

---

# 18. Tìm kiếm toàn hệ thống

Tạo thanh tìm kiếm chung.

Cho phép tìm:

* Tên tài liệu.
* Nội dung tài liệu.
* Công việc.
* Người phụ trách.
* Dự án.
* Phòng ban.
* Báo cáo.
* Tags.
* Nội dung OCR.

Kết hợp:

* Tìm kiếm chính xác.
* Full-text search.
* Semantic search.
* Lọc nâng cao.

Kết quả phải hiển thị:

* Loại kết quả.
* Tiêu đề.
* Đoạn nội dung phù hợp.
* Nguồn.
* Ngày.
* Dự án.
* Phòng ban.
* Độ liên quan.
* Nút mở nội dung.

---

# 19. Thông báo và lịch tự động

Tạo notification center.

Thông báo cho người dùng khi:

* Tài liệu xử lý xong.
* Tài liệu xử lý lỗi.
* Báo cáo tạo xong.
* Công việc sắp đến hạn.
* Công việc quá hạn.
* Báo cáo chờ duyệt.
* Báo cáo được duyệt.
* AI phát hiện dữ liệu mâu thuẫn.
* Công việc thiếu tài liệu minh chứng.

Tạo scheduler cho phép:

* Tự động tạo báo cáo mỗi tuần.
* Chọn ngày và giờ tạo.
* Chọn phòng ban.
* Chọn dự án.
* Chọn mẫu.
* Chọn người nhận.
* Chỉ tạo bản nháp.
* Không tự động phê duyệt.

Thông báo trong web là bắt buộc.

Email thông báo là tính năng tùy chọn và chỉ hoạt động khi người dùng đã cấu hình SMTP.

---

# 20. Cấu hình AI

Tạo trang cấu hình AI.

## Ollama

* Base URL.
* Chat model.
* Embedding model.
* Timeout.
* Số context.
* Nút kiểm tra kết nối.
* Nút tải danh sách model.

## OpenAI

* API key.
* Base URL khi cần.
* Chat model.
* Embedding model.
* Timeout.
* Nút kiểm tra kết nối.

API key phải được che trên giao diện.

Không ghi API key ra log.

Không gửi tài liệu tới OpenAI nếu quản trị viên chưa bật rõ ràng tùy chọn cho phép sử dụng AI cloud.

Có cảnh báo trước khi bật AI cloud:

“Dữ liệu được chọn có thể được gửi tới dịch vụ AI bên ngoài để xử lý.”

## Chế độ không dùng AI

Các chức năng sau vẫn hoạt động:

* Upload.
* Quản lý tài liệu.
* Timeline.
* Báo cáo thủ công.
* Export.
* Dashboard.
* Tìm kiếm từ khóa.
* Backup và restore.

---

# 21. Cơ sở dữ liệu

Thiết kế database ít nhất gồm các bảng:

* users
* roles
* permissions
* user_roles
* departments
* projects
* project_members
* tags
* document_types
* documents
* document_versions
* document_chunks
* document_links
* timeline_items
* timeline_dependencies
* timeline_item_assignees
* timeline_item_documents
* weekly_reports
* report_sections
* report_items
* report_versions
* report_sources
* report_templates
* report_template_sections
* ai_providers
* ai_settings
* processing_jobs
* scheduled_jobs
* notifications
* comments
* application_settings
* audit_logs
* backup_records

Thiết kế:

* Primary key rõ ràng.
* Foreign key đầy đủ.
* Unique constraint phù hợp.
* Index cho trường tìm kiếm.
* Index cho thời gian.
* Index cho trạng thái.
* Soft delete.
* Created at.
* Updated at.
* Created by.
* Updated by.
* Optimistic locking hoặc version field cho các dữ liệu dễ xung đột.

Tạo Alembic migration hoàn chỉnh.

Tạo ERD bằng Mermaid trong:

`docs/database.md`

---

# 22. API

Thiết kế REST API rõ ràng.

Các nhóm endpoint:

* `/api/auth`
* `/api/users`
* `/api/roles`
* `/api/departments`
* `/api/projects`
* `/api/documents`
* `/api/document-processing`
* `/api/timeline`
* `/api/reports`
* `/api/report-templates`
* `/api/search`
* `/api/assistant`
* `/api/ai-settings`
* `/api/notifications`
* `/api/schedules`
* `/api/backups`
* `/api/audit-logs`
* `/api/settings`
* `/api/health`

Yêu cầu:

* Validate request.
* Chuẩn hóa response.
* Có mã lỗi rõ ràng.
* Pagination.
* Sorting.
* Filtering.
* Rate limiting cho API AI và đăng nhập.
* OpenAPI documentation.
* Health check.
* Readiness check.
* API versioning nếu phù hợp.
* Không trả stack trace hoặc thông tin nhạy cảm cho frontend.

---

# 23. Background jobs

Các tác vụ sau phải chạy nền:

* OCR.
* Trích xuất tài liệu.
* Chia chunk.
* Tạo embedding.
* Phân tích timeline.
* Liên kết tài liệu với công việc.
* Tạo báo cáo.
* Export báo cáo.
* Backup.
* Re-index tài liệu.

Mỗi job phải có:

* Job ID.
* Loại job.
* Trạng thái.
* Phần trăm tiến độ.
* Thời gian bắt đầu.
* Thời gian kết thúc.
* Số lần thử lại.
* Thông báo lỗi.
* Người tạo.
* Đối tượng liên quan.

Frontend phải hiển thị tiến độ xử lý.

Có retry với giới hạn hợp lý.

Không retry vô hạn.

Có khả năng hủy job nếu an toàn.

---

# 24. Backup và khôi phục

Tạo chức năng backup:

* Database.
* File tài liệu.
* Cấu hình không nhạy cảm.
* Mẫu báo cáo.
* Metadata.
* Audit log nếu được chọn.

Backup thành một file nén.

Không đưa API key hoặc mật khẩu dạng rõ vào backup.

Cho phép:

* Backup thủ công.
* Backup tự động theo lịch.
* Danh sách các bản backup.
* Tải bản backup.
* Xóa bản backup.
* Kiểm tra tính hợp lệ.
* Khôi phục từ backup.

Trước khi restore:

* Hiển thị cảnh báo.
* Tạo backup an toàn hiện tại.
* Kiểm tra phiên bản database.
* Kiểm tra checksum.
* Yêu cầu xác nhận của Administrator.

Viết hướng dẫn backup và restore trong:

`docs/backup-restore.md`

---

# 25. Audit log

Ghi lại các hành động quan trọng:

* Đăng nhập.
* Đăng nhập thất bại.
* Đăng xuất.
* Tạo tài khoản.
* Khóa tài khoản.
* Upload tài liệu.
* Xóa tài liệu.
* Khôi phục tài liệu.
* Chỉnh sửa timeline.
* Tạo báo cáo.
* Sửa báo cáo.
* Duyệt báo cáo.
* Export báo cáo.
* Thay đổi cấu hình AI.
* Backup.
* Restore.
* Thay đổi quyền.

Audit log gồm:

* Người thực hiện.
* Hành động.
* Đối tượng.
* Thời gian.
* IP.
* User agent.
* Dữ liệu trước và sau ở mức phù hợp.
* Kết quả thành công hoặc thất bại.

Không lưu:

* Mật khẩu.
* API key.
* Token.
* Toàn bộ nội dung tài liệu nhạy cảm.

---

# 26. Thiết kế giao diện

Giao diện phải hiện đại, dễ sử dụng với người không chuyên về công nghệ.

Menu chính:

1. Tổng quan.
2. Tài liệu.
3. Timeline.
4. Báo cáo tuần.
5. Trợ lý tài liệu.
6. Dự án.
7. Phòng ban.
8. Thông báo.
9. Quản trị.
10. Cài đặt.

Các trang cần tạo:

* Đăng nhập.
* Đổi mật khẩu.
* Dashboard.
* Danh sách tài liệu.
* Upload tài liệu.
* Chi tiết tài liệu.
* Xem trước tài liệu.
* Timeline list.
* Timeline Kanban.
* Timeline Calendar.
* Timeline Gantt.
* Import timeline.
* Danh sách báo cáo.
* Tạo báo cáo.
* Chỉnh sửa báo cáo.
* Xem báo cáo.
* Quản lý mẫu báo cáo.
* Trợ lý tài liệu.
* Quản lý dự án.
* Quản lý phòng ban.
* Quản lý người dùng.
* Cấu hình AI.
* Cấu hình hệ thống.
* Lịch tự động.
* Backup và restore.
* Audit log.
* Thùng rác.
* Trang lỗi 403.
* Trang lỗi 404.
* Trang lỗi 500.

Yêu cầu UX:

* Có loading state.
* Có empty state.
* Có error state.
* Có skeleton loading.
* Có toast thông báo.
* Có hộp xác nhận khi xóa.
* Có breadcrumb.
* Có tooltip.
* Có tìm kiếm.
* Có pagination.
* Có bộ lọc.
* Có lưu bộ lọc gần nhất.
* Không tải lại toàn bộ trang khi không cần thiết.
* Giao diện tiếng Việt tự nhiên, không dịch máy cứng nhắc.
* Hỗ trợ màn hình laptop thông thường.
* Hỗ trợ bàn phím và accessibility cơ bản.

---

# 27. Bảo mật

Thực hiện tối thiểu:

* Password hashing an toàn.
* Authentication.
* Authorization.
* Input validation.
* Output encoding.
* CORS cấu hình rõ ràng.
* CSRF protection nếu dùng cookie session.
* Rate limiting.
* File type validation.
* Kiểm tra MIME type thực tế.
* Chống path traversal.
* Chống upload file thực thi.
* Random hóa tên file lưu trữ.
* Không để file upload trong thư mục public.
* Chống SQL injection bằng ORM và parameterized query.
* Chống XSS trong trình soạn thảo.
* Chống IDOR.
* Bảo vệ endpoint quản trị.
* Security headers.
* Giới hạn kích thước request.
* Không hiển thị secret trên frontend.
* Không commit secret vào Git.
* Không ghi secret vào log.
* Sanitize tên file.
* Kiểm tra quyền trước khi tải file.
* Có cấu hình HTTPS khi triển khai trong mạng nội bộ.

Tạo tài liệu:

`docs/security.md`

---

# 28. Kiểm thử

Tạo kiểm thử thực tế.

## Backend

* Unit test.
* API integration test.
* Database test.
* Authentication test.
* Authorization test.
* Upload test.
* Document processing test.
* Timeline test.
* Report generation test.
* Export test.
* Backup test.
* AI provider mock test.
* Kiểm tra chống truy cập trái phép.

## Frontend

* Component test.
* Form validation test.
* Permission rendering test.
* Upload flow test.
* Timeline flow test.
* Report editing test.

## End-to-end

Sử dụng Playwright hoặc công cụ tương đương để kiểm tra:

1. Đăng nhập.
2. Đổi mật khẩu.
3. Tạo dự án.
4. Tạo phòng ban.
5. Upload tài liệu.
6. Chờ xử lý.
7. Tạo timeline.
8. Liên kết tài liệu.
9. Tạo báo cáo tuần.
10. Chỉnh sửa báo cáo.
11. Duyệt báo cáo.
12. Export DOCX hoặc PDF.
13. Viewer không thể chỉnh sửa.
14. Administrator có thể xem audit log.

Tạo dữ liệu seed để kiểm thử nhưng không phụ thuộc dữ liệu seed trong chức năng chính.

---

# 29. Dữ liệu demo

Tạo bộ dữ liệu demo bằng tiếng Việt gồm:

* 1 tài khoản Administrator.
* 1 tài khoản Editor.
* 1 tài khoản Viewer.
* 2 phòng ban.
* 2 dự án.
* Một số timeline mẫu.
* Một số công việc hoàn thành.
* Một số công việc đang thực hiện.
* Một công việc quá hạn.
* Một báo cáo tuần mẫu.
* Một mẫu báo cáo hành chính.

Thông tin đăng nhập demo phải được ghi rõ trong README và chỉ dùng cho môi trường development.

Bắt buộc đổi mật khẩu mặc định trong production.

---

# 30. Docker Compose

Tạo `docker-compose.yml` có các service:

* frontend
* backend
* postgres
* redis
* worker
* scheduler
* ollama tùy chọn
* minio tùy chọn

Yêu cầu:

* Persistent volumes.
* Health checks.
* Restart policy hợp lý.
* Environment variables.
* Network nội bộ.
* Không expose database ra Internet theo mặc định.
* Có profile cho Ollama.
* Có profile cho MinIO.
* Có file cấu hình development và production nếu cần.

Mục tiêu là người dùng có thể chạy bằng lệnh tương tự:

`docker compose up -d --build`

Sau đó truy cập web bằng trình duyệt.

---

# 31. Script cài đặt

Tạo:

* `scripts/setup-windows.ps1`
* `scripts/setup-linux.sh`
* `scripts/start-windows.ps1`
* `scripts/start-linux.sh`
* `scripts/stop-windows.ps1`
* `scripts/stop-linux.sh`
* `scripts/backup.ps1`
* `scripts/backup.sh`
* `scripts/restore.ps1`
* `scripts/restore.sh`

Script phải:

* Kiểm tra dependency.
* Tạo `.env` từ `.env.example` nếu chưa có.
* Tạo thư mục dữ liệu.
* Khởi động service.
* Chạy migration.
* Tạo tài khoản admin ban đầu.
* Hiển thị địa chỉ truy cập.
* Hiển thị lỗi rõ ràng.

---

# 32. Tài liệu dự án

Tạo đầy đủ:

* `README.md`
* `AGENTS.md`
* `docs/architecture.md`
* `docs/database.md`
* `docs/api.md`
* `docs/security.md`
* `docs/deployment-windows.md`
* `docs/deployment-linux.md`
* `docs/user-guide.md`
* `docs/admin-guide.md`
* `docs/ai-configuration.md`
* `docs/backup-restore.md`
* `docs/troubleshooting.md`
* `docs/implementation-plan.md`
* `docs/test-plan.md`

README bằng tiếng Việt và phải có:

1. Giới thiệu hệ thống.
2. Chức năng.
3. Kiến trúc.
4. Yêu cầu máy.
5. Hướng dẫn cài trên Windows.
6. Hướng dẫn cài trên Ubuntu.
7. Cách chạy bằng Docker.
8. Cách chạy development.
9. Cấu hình Ollama.
10. Cấu hình OpenAI.
11. Tài khoản demo.
12. Cách backup.
13. Cách restore.
14. Cách xử lý lỗi thường gặp.
15. Cấu trúc thư mục.
16. Lệnh kiểm thử.

`AGENTS.md` phải hướng dẫn Codex và các coding agent khác về:

* Kiến trúc repository.
* Quy tắc viết code.
* Quy tắc đặt tên.
* Lệnh cài đặt.
* Lệnh chạy.
* Lệnh migration.
* Lệnh test.
* Lệnh lint.
* Quy tắc bảo mật.
* Những file không được sửa tùy tiện.
* Cách thêm module mới.
* Definition of Done.

---

# 33. Cấu trúc thư mục đề xuất

Thiết kế repository theo dạng monorepo:

```text
local-weekly-report-ai/
├── frontend/
├── backend/
├── worker/
├── infrastructure/
├── scripts/
├── docs/
├── storage/
│   ├── documents/
│   ├── exports/
│   ├── backups/
│   ├── temp/
│   └── logs/
├── tests/
├── docker-compose.yml
├── docker-compose.dev.yml
├── .env.example
├── .gitignore
├── README.md
└── AGENTS.md
```

Có thể điều chỉnh nếu có lý do kỹ thuật hợp lý nhưng phải giữ cấu trúc rõ ràng.

---

# 34. Quy trình thực hiện bắt buộc

Hãy thực hiện theo thứ tự:

## Bước 1: Kiểm tra repository

* Xem toàn bộ cấu trúc hiện tại.
* Xác định file và chức năng đã có.
* Không ghi đè tùy tiện.
* Kiểm tra Git status.
* Xác định công nghệ hiện tại nếu có.

## Bước 2: Lập kế hoạch

Tạo:

`docs/implementation-plan.md`

Trong đó chia thành các giai đoạn, module, dependency và tiêu chí hoàn thành.

Không dừng lại sau khi tạo kế hoạch.

## Bước 3: Tạo nền tảng dự án

* Backend.
* Frontend.
* Database.
* Docker.
* Authentication.
* Migration.
* Seed data.

## Bước 4: Tạo các module nghiệp vụ

* Documents.
* Timeline.
* Reports.
* AI.
* Search.
* Export.
* Notifications.
* Administration.
* Backup.
* Audit log.

## Bước 5: Hoàn thiện giao diện

Kết nối toàn bộ giao diện với API thật.

## Bước 6: Kiểm thử

* Cài dependency.
* Chạy migration.
* Chạy lint.
* Chạy type check.
* Chạy unit test.
* Chạy integration test.
* Chạy end-to-end test.
* Chạy Docker Compose.
* Kiểm tra health endpoint.
* Kiểm tra upload và tạo báo cáo.

## Bước 7: Sửa lỗi

Không bỏ qua test lỗi.

Phân tích nguyên nhân và sửa cho đến khi các luồng chính hoạt động.

## Bước 8: Hoàn thiện tài liệu

Cập nhật README và toàn bộ tài liệu triển khai.

---

# 35. Tiêu chí nghiệm thu

Dự án chỉ được coi là hoàn thành khi:

1. Có thể khởi động bằng Docker Compose.
2. Có thể đăng nhập.
3. Có phân quyền Administrator, Editor và Viewer.
4. Có thể tạo phòng ban và dự án.
5. Có thể upload ít nhất PDF, DOCX, XLSX và hình ảnh.
6. Có thể trích xuất nội dung tài liệu.
7. Có OCR cho tài liệu scan và hình ảnh.
8. Có thể tạo timeline.
9. Có thể import timeline từ Excel hoặc CSV.
10. Có thể liên kết tài liệu với timeline.
11. Có thể tạo báo cáo theo tuần.
12. Báo cáo có nguồn tham chiếu.
13. Có thể chỉnh sửa báo cáo.
14. Có thể lưu phiên bản.
15. Có thể duyệt báo cáo.
16. Có thể xuất DOCX và PDF.
17. Có thể tìm kiếm tài liệu.
18. Có trợ lý hỏi đáp tài liệu.
19. Có dashboard.
20. Có thông báo.
21. Có audit log.
22. Có backup và restore.
23. Có cấu hình Ollama.
24. Có cấu hình OpenAI tùy chọn.
25. Hệ thống vẫn dùng được khi không bật AI.
26. Không có lỗi nghiêm trọng trên console.
27. Không có API chính trả lỗi 500 trong luồng kiểm thử.
28. Các bài test quan trọng chạy thành công.
29. README đủ để một người khác cài đặt.
30. Không có secret thật trong repository.

---

# 36. Yêu cầu khi kết thúc công việc

Sau khi hoàn thành, hãy cung cấp báo cáo cuối cùng gồm:

1. Những chức năng đã xây dựng.
2. Cấu trúc thư mục.
3. Kiến trúc đã sử dụng.
4. Database đã tạo.
5. Các API chính.
6. Các trang giao diện.
7. Các bài test đã chạy.
8. Kết quả test.
9. Các lỗi đã sửa.
10. Những giới hạn còn lại nếu có.
11. Hướng dẫn chạy trên Windows.
12. Hướng dẫn chạy trên Ubuntu.
13. Lệnh khởi động Docker.
14. Địa chỉ truy cập.
15. Tài khoản development.
16. Cách cấu hình Ollama.
17. Cách cấu hình OpenAI.
18. Cách backup và restore.

Không chỉ nói “đã hoàn thành”. Phải chạy các lệnh cần thiết và báo cáo kết quả thực tế.

Nếu một chức năng không thể hoàn thành do giới hạn môi trường, hãy:

* Hoàn thành tối đa phần mã nguồn.
* Ghi rõ chức năng nào chưa kiểm chứng.
* Ghi rõ lý do.
* Đưa ra lệnh chính xác để người dùng kiểm chứng.
* Không tuyên bố rằng chức năng đã hoạt động nếu chưa chạy thử.

Bắt đầu bằng việc kiểm tra repository hiện tại, sau đó lập kế hoạch và trực tiếp triển khai toàn bộ hệ thống.

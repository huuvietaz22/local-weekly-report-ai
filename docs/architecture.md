# Kiến trúc xử lý tài liệu

```mermaid
flowchart LR
  API[FastAPI enqueue] --> Redis[(Redis/RQ)] --> Worker[RQ worker]
  Worker --> Storage[(Local storage)]
  Worker --> OCR[Tesseract vie+eng]
  Worker --> DB[(PostgreSQL jobs/extractions/chunks)]
```

API không xử lý file nặng trong request. Worker và backend dùng chung bind mount `storage`;
đường dẫn thật không xuất hiện trong response. RQ được chọn vì phù hợp Redis sẵn có và đủ
cho retry hữu hạn của 4A.

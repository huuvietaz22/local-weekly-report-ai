import hashlib
import os
import re
import shutil
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

from fastapi import UploadFile

from app.config import Settings
from app.errors import AppError

MIME_BY_EXTENSION = {
    "pdf": {"application/pdf"},
    "docx": {"application/vnd.openxmlformats-officedocument.wordprocessingml.document"},
    "xlsx": {"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"},
    "pptx": {"application/vnd.openxmlformats-officedocument.presentationml.presentation"},
    "txt": {"text/plain"},
    "md": {"text/markdown", "text/plain"},
    "csv": {"text/csv", "application/csv", "text/plain"},
    "png": {"image/png"},
    "jpg": {"image/jpeg"},
    "jpeg": {"image/jpeg"},
}


@dataclass(frozen=True)
class StoredUpload:
    original_filename: str
    stored_filename: str
    relative_path: str
    extension: str
    mime_type: str
    size: int
    sha256: str


class DocumentStorage(Protocol):
    async def save(
        self, upload: UploadFile, document_id: uuid.UUID, version_id: uuid.UUID
    ) -> StoredUpload: ...
    def resolve(self, relative_path: str) -> Path: ...
    def delete(self, relative_path: str) -> None: ...


def sanitize_filename(filename: str) -> str:
    if not filename or filename in {".", ".."} or "/" in filename or "\\" in filename:
        raise AppError(400, "INVALID_FILENAME", "Tên file không hợp lệ hoặc chứa đường dẫn.")
    cleaned = re.sub(r"[\x00-\x1f<>:\"|?*]", "_", Path(filename).name).strip(" .")
    if not cleaned:
        raise AppError(400, "INVALID_FILENAME", "Tên file không hợp lệ.")
    return cleaned[:255]


def signature_matches(extension: str, header: bytes) -> bool:
    if extension == "pdf":
        return header.startswith(b"%PDF-")
    if extension == "png":
        return header.startswith(b"\x89PNG\r\n\x1a\n")
    if extension in {"jpg", "jpeg"}:
        return header.startswith(b"\xff\xd8\xff")
    if extension in {"docx", "xlsx", "pptx"}:
        return header.startswith(b"PK\x03\x04")
    if extension in {"txt", "md", "csv"}:
        return b"\x00" not in header
    return False


class LocalDocumentStorage:
    def __init__(self, settings: Settings):
        self.root = Path(settings.document_storage_path).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.max_bytes = settings.max_upload_size_mb * 1024 * 1024
        self.allowed = {
            item.strip().lower().lstrip(".")
            for item in settings.allowed_document_extensions.split(",")
            if item.strip()
        }

    def resolve(self, relative_path: str) -> Path:
        candidate = (self.root / relative_path).resolve()
        if candidate != self.root and self.root not in candidate.parents:
            raise AppError(400, "INVALID_STORAGE_PATH", "Đường dẫn lưu trữ không hợp lệ.")
        return candidate

    async def save(
        self, upload: UploadFile, document_id: uuid.UUID, version_id: uuid.UUID
    ) -> StoredUpload:
        original = sanitize_filename(upload.filename or "")
        extension = Path(original).suffix.lower().lstrip(".")
        if extension not in self.allowed or extension not in MIME_BY_EXTENSION:
            raise AppError(415, "UNSUPPORTED_FILE_TYPE", "Định dạng file không được hỗ trợ.")
        client_mime = (upload.content_type or "").lower().split(";")[0]
        if client_mime not in MIME_BY_EXTENSION[extension]:
            raise AppError(415, "MIME_TYPE_MISMATCH", "MIME type không phù hợp với phần mở rộng.")
        now = datetime.now(UTC)
        stored_filename = f"{uuid.uuid4().hex}.{extension}"
        relative_dir = Path(str(now.year), f"{now.month:02d}", str(document_id), str(version_id))
        relative_path = (relative_dir / stored_filename).as_posix()
        final_path = self.resolve(relative_path)
        temp_path = self.resolve(f".tmp/{uuid.uuid4().hex}.upload")
        temp_path.parent.mkdir(parents=True, exist_ok=True)
        digest = hashlib.sha256()
        size = 0
        header = b""
        try:
            with temp_path.open("xb") as output:
                while chunk := await upload.read(1024 * 1024):
                    if not header:
                        header = chunk[:8192]
                    size += len(chunk)
                    if size > self.max_bytes:
                        raise AppError(413, "FILE_TOO_LARGE", "File vượt quá dung lượng cho phép.")
                    digest.update(chunk)
                    output.write(chunk)
            if size == 0:
                raise AppError(422, "EMPTY_FILE", "Không thể tải lên file rỗng.")
            if not signature_matches(extension, header):
                raise AppError(
                    415, "FILE_SIGNATURE_MISMATCH", "Nội dung file không đúng định dạng khai báo."
                )
            final_path.parent.mkdir(parents=True, exist_ok=True)
            os.replace(temp_path, final_path)
            return StoredUpload(
                original,
                stored_filename,
                relative_path,
                extension,
                client_mime,
                size,
                digest.hexdigest(),
            )
        except Exception:
            temp_path.unlink(missing_ok=True)
            final_path.unlink(missing_ok=True)
            raise
        finally:
            await upload.close()

    def delete(self, relative_path: str) -> None:
        path = self.resolve(relative_path)
        path.unlink(missing_ok=True)
        parent = path.parent
        if parent != self.root and parent.exists() and not any(parent.iterdir()):
            shutil.rmtree(parent)

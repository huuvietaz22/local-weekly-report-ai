from functools import lru_cache

from pydantic import AnyHttpUrl, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Local Weekly Report AI API"
    app_env: str = "development"
    database_url: str = "postgresql+asyncpg://weekly_report:password@localhost:5432/weekly_report"
    redis_url: str = "redis://localhost:6379/0"
    session_cookie_name: str = "auth_session"
    csrf_cookie_name: str = "csrf_token"
    session_ttl_minutes: int = 480
    login_max_attempts: int = 5
    login_lock_minutes: int = 15
    cookie_secure: bool = False
    development_admin_username: str = "admin"
    development_admin_password: str = "Admin123!ChangeMe"
    development_admin_email: str = "admin@example.com"
    max_upload_size_mb: int = 50
    max_upload_files: int = 10
    document_storage_path: str = "storage/documents"
    allowed_document_extensions: str = "pdf,docx,xlsx,pptx,txt,md,csv,png,jpg,jpeg"
    backend_cors_origins: list[AnyHttpUrl] = Field(
        default_factory=lambda: [AnyHttpUrl("http://localhost:3000")]
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()

from typing import Literal

from pydantic import BaseModel


class ServiceStatus(BaseModel):
    status: Literal["ok", "error"]
    message: str | None = None


class HealthResponse(BaseModel):
    status: Literal["ok", "error"]
    application: str
    services: dict[str, ServiceStatus]

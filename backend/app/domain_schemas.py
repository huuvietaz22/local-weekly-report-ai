import re
import unicodedata
import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

ProjectStatus = Literal["planned", "active", "on_hold", "completed", "cancelled"]
ProjectPriority = Literal["low", "medium", "high", "urgent"]
ProjectRole = Literal["manager", "coordinator", "member", "viewer"]


class PageMeta(BaseModel):
    total: int
    page: int
    page_size: int
    pages: int


class UserSummary(BaseModel):
    id: uuid.UUID
    username: str
    full_name: str
    email: str | None


class DepartmentBase(BaseModel):
    code: str = Field(pattern=r"^[A-Za-z0-9._-]+$", min_length=2, max_length=50)
    name: str = Field(min_length=2, max_length=150)
    description: str | None = Field(default=None, max_length=5000)
    parent_id: uuid.UUID | None = None
    manager_id: uuid.UUID | None = None
    email: EmailStr | None = None
    phone: str | None = Field(default=None, pattern=r"^[0-9+(). -]{7,30}$")
    address: str | None = Field(default=None, max_length=500)
    is_active: bool = True

    @field_validator("code")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        return value.strip().upper()


class DepartmentCreate(DepartmentBase):
    member_ids: list[uuid.UUID] = []


class DepartmentUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    description: str | None = Field(default=None, max_length=5000)
    parent_id: uuid.UUID | None = None
    manager_id: uuid.UUID | None = None
    email: EmailStr | None = None
    phone: str | None = Field(default=None, pattern=r"^[0-9+(). -]{7,30}$")
    address: str | None = Field(default=None, max_length=500)
    is_active: bool | None = None
    member_ids: list[uuid.UUID] | None = None


class DepartmentResponse(DepartmentBase):
    id: uuid.UUID
    manager: UserSummary | None
    member_count: int
    project_count: int
    deleted_at: datetime | None
    created_at: datetime
    updated_at: datetime


class DepartmentTreeNode(DepartmentResponse):
    children: list["DepartmentTreeNode"] = []


class DepartmentPage(BaseModel):
    items: list[DepartmentResponse]
    meta: PageMeta


class TagBase(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    slug: str | None = Field(default=None, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    color: str = Field(default="#16735B", pattern=r"^#[0-9A-Fa-f]{6}$")
    is_active: bool = True

    @field_validator("name")
    @classmethod
    def trim_name(cls, value: str) -> str:
        return " ".join(value.split())


class TagCreate(TagBase):
    pass


class TagUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    slug: str | None = Field(default=None, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    color: str | None = Field(default=None, pattern=r"^#[0-9A-Fa-f]{6}$")
    is_active: bool | None = None


class TagResponse(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    description: str | None
    color: str
    is_active: bool
    deleted_at: datetime | None
    created_at: datetime
    updated_at: datetime


class TagPage(BaseModel):
    items: list[TagResponse]
    meta: PageMeta


class ProjectBase(BaseModel):
    code: str = Field(pattern=r"^[A-Za-z0-9._-]+$", min_length=2, max_length=50)
    name: str = Field(min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    department_id: uuid.UUID
    owner_id: uuid.UUID
    start_date: date
    end_date: date | None = None
    actual_end_date: date | None = None
    priority: ProjectPriority = "medium"
    status: ProjectStatus = "planned"
    progress: int = Field(default=0, ge=0, le=100)
    budget: Decimal | None = Field(default=None, ge=0)
    is_active: bool = True

    @field_validator("code")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        return value.strip().upper()

    @model_validator(mode="after")
    def validate_project(self) -> "ProjectBase":
        if self.end_date and self.start_date > self.end_date:
            raise ValueError("Ngày bắt đầu không được sau ngày kết thúc.")
        if self.status == "completed" and self.progress != 100:
            raise ValueError("Dự án hoàn thành phải có tiến độ 100%.")
        return self


class ProjectCreate(ProjectBase):
    tag_ids: list[uuid.UUID] = []


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    department_id: uuid.UUID | None = None
    owner_id: uuid.UUID | None = None
    start_date: date | None = None
    end_date: date | None = None
    actual_end_date: date | None = None
    priority: ProjectPriority | None = None
    status: ProjectStatus | None = None
    progress: int | None = Field(default=None, ge=0, le=100)
    budget: Decimal | None = Field(default=None, ge=0)
    is_active: bool | None = None


class ProjectMemberCreate(BaseModel):
    user_id: uuid.UUID
    project_role: ProjectRole


class ProjectMemberUpdate(BaseModel):
    project_role: ProjectRole


class ProjectMemberResponse(BaseModel):
    id: uuid.UUID
    user: UserSummary
    project_role: ProjectRole
    joined_at: datetime
    left_at: datetime | None
    is_active: bool


class ProjectResponse(ProjectBase):
    id: uuid.UUID
    department: DepartmentResponse
    owner: UserSummary
    members: list[ProjectMemberResponse]
    tags: list[TagResponse]
    member_count: int
    deleted_at: datetime | None
    created_at: datetime
    updated_at: datetime


class ProjectPage(BaseModel):
    items: list[ProjectResponse]
    meta: PageMeta


class TagAssignment(BaseModel):
    tag_ids: list[uuid.UUID] = Field(min_length=1)


def slugify(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value.lower().replace("đ", "d"))
    ascii_value = "".join(
        character for character in normalized if not unicodedata.combining(character)
    )
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_value).strip("-")
    if not slug:
        raise ValueError("Slug không hợp lệ.")
    return slug

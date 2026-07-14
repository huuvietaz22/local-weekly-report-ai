import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


class RoleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str
    permissions: list[str] = []


class UserResponse(BaseModel):
    id: uuid.UUID
    username: str
    email: EmailStr | None
    full_name: str
    is_active: bool
    is_locked: bool
    must_change_password: bool
    locked_until: datetime | None
    roles: list[RoleResponse]
    created_at: datetime
    updated_at: datetime
    version: int


class LoginRequest(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=1, max_length=256)


class LoginResponse(BaseModel):
    user: UserResponse


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=256)
    new_password: str = Field(min_length=12, max_length=128)
    confirm_password: str = Field(min_length=12, max_length=128)

    @field_validator("new_password")
    @classmethod
    def validate_password_strength(cls, value: str) -> str:
        requirements = (
            any(character.islower() for character in value),
            any(character.isupper() for character in value),
            any(character.isdigit() for character in value),
            any(not character.isalnum() for character in value),
        )
        if not all(requirements):
            raise ValueError("Mật khẩu phải có chữ hoa, chữ thường, số và ký tự đặc biệt.")
        return value

    @model_validator(mode="after")
    def passwords_match(self) -> "ChangePasswordRequest":
        if self.new_password != self.confirm_password:
            raise ValueError("Mật khẩu xác nhận không khớp.")
        if self.current_password == self.new_password:
            raise ValueError("Mật khẩu mới phải khác mật khẩu hiện tại.")
        return self


class UserCreateRequest(BaseModel):
    username: str = Field(pattern=r"^[a-zA-Z0-9._-]+$", min_length=3, max_length=50)
    email: EmailStr | None = None
    full_name: str = Field(min_length=2, max_length=150)
    password: str = Field(min_length=12, max_length=128)
    role_ids: list[uuid.UUID] = Field(min_length=1)

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, value: str) -> str:
        ChangePasswordRequest.validate_password_strength(value)
        return value


class UserUpdateRequest(BaseModel):
    email: EmailStr | None = None
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    is_active: bool | None = None
    role_ids: list[uuid.UUID] | None = Field(default=None, min_length=1)
    version: int = Field(ge=1)


class UsersPageResponse(BaseModel):
    items: list[UserResponse]
    total: int
    page: int
    page_size: int


class MessageResponse(BaseModel):
    message: str

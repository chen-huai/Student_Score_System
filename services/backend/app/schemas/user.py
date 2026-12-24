import uuid
from datetime import datetime
from pydantic import BaseModel, EmailStr


class PermissionSchema(BaseModel):
    id: uuid.UUID
    resource: str
    action: str
    description: str | None

    class Config:
        from_attributes = True


class RoleSchema(BaseModel):
    id: uuid.UUID
    name: str
    display_name: str
    description: str | None
    is_system: bool
    permissions: list[PermissionSchema] = []

    class Config:
        from_attributes = True


class RoleCreate(BaseModel):
    name: str
    display_name: str
    description: str | None = None


class RoleUpdatePermissions(BaseModel):
    permission_ids: list[uuid.UUID]


class UserSchema(BaseModel):
    id: uuid.UUID
    username: str
    real_name: str | None
    email: str
    phone: str | None
    avatar: str | None
    enrollment_year: int | None
    is_active: bool
    roles: list[RoleSchema] = []
    created_at: datetime

    class Config:
        from_attributes = True


class UserBriefSchema(BaseModel):
    """轻量用户信息，用于批量查询"""
    id: uuid.UUID
    username: str
    real_name: str | None
    enrollment_year: int | None

    class Config:
        from_attributes = True


class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    real_name: str | None = None
    phone: str | None = None
    enrollment_year: int | None = None
    role_ids: list[uuid.UUID] = []


class UserUpdate(BaseModel):
    email: EmailStr | None = None
    real_name: str | None = None
    phone: str | None = None
    avatar: str | None = None
    enrollment_year: int | None = None
    is_active: bool | None = None


class ResetPassword(BaseModel):
    new_password: str


class UserAssignRoles(BaseModel):
    role_ids: list[uuid.UUID]


class PageResult(BaseModel):
    items: list[UserSchema]
    total: int
    page: int
    page_size: int

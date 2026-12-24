from pydantic import BaseModel, EmailStr, field_validator
import re


class RegisterRequest(BaseModel):
    username: str
    email: EmailStr
    password: str
    phone: str | None = None

    @field_validator("username")
    @classmethod
    def username_valid(cls, v: str) -> str:
        if not re.match(r"^[a-zA-Z0-9_]{3,50}$", v):
            raise ValueError("用户名只能包含字母、数字和下划线，长度3-50")
        return v

    @field_validator("password")
    @classmethod
    def password_valid(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("密码至少8位")
        if not re.search(r"[A-Z]", v):
            raise ValueError("密码需包含至少一个大写字母")
        if not re.search(r"\d", v):
            raise ValueError("密码需包含至少一个数字")
        return v


class LoginRequest(BaseModel):
    username: str   # 支持用户名/邮箱/手机号
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # 秒


class RefreshRequest(BaseModel):
    refresh_token: str


class UserInfo(BaseModel):
    id: str
    username: str
    real_name: str | None = None
    email: str
    phone: str | None
    avatar: str | None
    enrollment_year: int | None = None
    is_active: bool
    roles: list[str]
    permissions: list[str]  # ["score:read", "score:create", ...]

    class Config:
        from_attributes = True


class ProfileUpdate(BaseModel):
    """当前登录用户可自行修改的基础信息"""
    real_name: str | None = None
    email: EmailStr | None = None
    phone: str | None = None
    enrollment_year: int | None = None

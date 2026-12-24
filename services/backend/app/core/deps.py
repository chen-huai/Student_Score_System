"""统一的 JWT 鉴权依赖：auth 模块需要 ORM 用户对象，其余业务模块使用 JWT payload。"""
import uuid

from fastapi import Depends, HTTPException, Security, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.security import decode_token
from app.db.base import get_db
from app.models.user import User

bearer_scheme = HTTPBearer()


def _decode_access_token(token: str) -> dict:
    try:
        payload = decode_token(token)
        if payload.get("type") != "access":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="无效的 token 类型")
        if not payload.get("sub"):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token 无效")
        return payload
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token 验证失败")


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Security(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """从 JWT 解析当前用户，返回 User ORM 对象（auth 模块使用）"""
    payload = _decode_access_token(credentials.credentials)
    try:
        user_id = uuid.UUID(str(payload["sub"]))
    except (ValueError, KeyError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token 无效")

    result = await db.execute(
        select(User).where(User.id == user_id).options(selectinload(User.roles))
    )
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户不存在或已禁用")
    return user


async def get_current_user_dict(
    credentials: HTTPAuthorizationCredentials = Security(bearer_scheme),
) -> dict:
    """直接解析 JWT，返回 payload 中的用户信息（业务模块使用，无需查库）"""
    payload = _decode_access_token(credentials.credentials)
    return {
        "id": payload.get("sub"),
        "roles": payload.get("roles", []),
        "permissions": payload.get("permissions", []),
    }


def require_permission(resource: str, action: str):
    """权限检查依赖工厂"""
    async def checker(user: dict = Depends(get_current_user_dict)):
        if "super_admin" in user.get("roles", []):
            return user
        if f"{resource}:{action}" not in user.get("permissions", []):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"无权限：{resource}:{action}",
            )
        return user
    return checker

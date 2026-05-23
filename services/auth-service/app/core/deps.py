from fastapi import Depends, HTTPException, Security, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.security import decode_token
from app.core.config import settings
from app.db.base import get_db
from app.models.user import User

bearer_scheme = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Security(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """从 JWT 解析当前用户"""
    token = credentials.credentials
    try:
        payload = decode_token(token)
        if payload.get("type") != "access":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="无效的 token 类型")
        user_id: str = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token 无效")
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token 验证失败")

    result = await db.execute(
        select(User).where(User.id == user_id).options(selectinload(User.roles))
    )
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户不存在或已禁用")
    return user


def require_permission(resource: str, action: str):
    """权限检查依赖工厂"""
    async def checker(current_user: User = Depends(get_current_user)):
        user_permissions = {
            f"{perm.resource}:{perm.action}"
            for role in current_user.roles
            for perm in role.permissions
        }
        # super_admin 拥有所有权限
        if any(role.name == "super_admin" for role in current_user.roles):
            return current_user
        if f"{resource}:{action}" not in user_permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"无权限：{resource}:{action}"
            )
        return current_user
    return checker


def require_internal(x_internal_key: str | None = None):
    """内部服务调用鉴权"""
    from fastapi import Header
    async def checker(x_internal_key: str | None = Header(default=None)):
        if x_internal_key != settings.INTERNAL_API_KEY:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无效的内部密钥")
    return checker

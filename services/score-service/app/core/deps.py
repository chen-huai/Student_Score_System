"""
JWT 本地验证：直接用共享 SECRET 解码，避免每次请求调用 auth-service。
仅 token 格式/签名校验；用户状态（禁用）由 auth-service 管理，
对安全要求极高的操作可额外调用 /internal/verify。
"""
import httpx
from jose import jwt, JWTError
from fastapi import Depends, HTTPException, Security, status, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.config import settings

bearer_scheme = HTTPBearer()


def _decode_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        if payload.get("type") != "access":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token 类型错误")
        return payload
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token 验证失败")


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Security(bearer_scheme),
) -> dict:
    """本地验证 JWT，返回 payload（含 user_id 和缓存的 permissions）"""
    payload = _decode_token(credentials.credentials)

    # payload 中存放用户基本信息（登录时由 auth-service 签入）
    return {
        "id": payload.get("sub"),
        "roles": payload.get("roles", []),
        "permissions": payload.get("permissions", []),
    }


def require_permission(resource: str, action: str):
    async def checker(user: dict = Depends(get_current_user)):
        if "super_admin" in user.get("roles", []):
            return user
        if f"{resource}:{action}" not in user.get("permissions", []):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"无权限：{resource}:{action}"
            )
        return user
    return checker

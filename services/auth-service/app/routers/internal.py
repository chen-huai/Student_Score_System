"""内部服务调用接口 - 仅供其他微服务使用"""
from fastapi import APIRouter, Header, HTTPException, status, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from jose import JWTError

from app.core.config import settings
from app.core.security import decode_token
from app.db.base import get_db
from app.models.user import User
from app.schemas.auth import UserInfo
from app.services.auth_service import build_user_info

router = APIRouter(prefix="/internal", tags=["内部接口"])


def _check_internal_key(x_internal_key: str | None = Header(default=None)):
    if x_internal_key != settings.INTERNAL_API_KEY:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无效的内部密钥")


@router.post("/verify", response_model=UserInfo, summary="验证 Token 并返回用户信息")
async def verify_token(
    payload: dict,
    db: AsyncSession = Depends(get_db),
    _=Depends(_check_internal_key),
):
    """其他服务通过此接口验证用户 Token，获取用户信息和权限列表"""
    token = payload.get("token")
    if not token:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="缺少 token")
    try:
        decoded = decode_token(token)
        user_id = decoded.get("sub")
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token 无效")

    result = await db.execute(
        select(User).where(User.id == user_id).options(selectinload(User.roles))
    )
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户不存在或已禁用")
    return build_user_info(user)

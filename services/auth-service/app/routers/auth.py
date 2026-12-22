from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.auth import RegisterRequest, LoginRequest, TokenResponse, RefreshRequest, UserInfo, ProfileUpdate
from app.services.auth_service import (
    register_user, login_user, refresh_access_token, logout_user, build_user_info, update_profile
)

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/register", response_model=dict, summary="注册")
async def register(data: RegisterRequest, db: AsyncSession = Depends(get_db)):
    user = await register_user(data, db)
    return {"message": "注册成功", "user_id": str(user.id)}


@router.post("/login", response_model=TokenResponse, summary="登录")
async def login(data: LoginRequest, db: AsyncSession = Depends(get_db)):
    return await login_user(data, db)


@router.post("/refresh", response_model=TokenResponse, summary="刷新 Token")
async def refresh(data: RefreshRequest, db: AsyncSession = Depends(get_db)):
    return await refresh_access_token(data.refresh_token, db)


@router.post("/logout", summary="注销")
async def logout(data: RefreshRequest, db: AsyncSession = Depends(get_db)):
    await logout_user(data.refresh_token, db)
    return {"message": "已注销"}


@router.get("/me", response_model=UserInfo, summary="当前用户信息")
async def me(current_user: User = Depends(get_current_user)):
    return build_user_info(current_user)


@router.put("/me", response_model=UserInfo, summary="修改当前用户基础信息")
async def update_me(
    data: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await update_profile(current_user, data, db)

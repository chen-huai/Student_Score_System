from datetime import datetime, timezone, timedelta

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from sqlalchemy.orm import selectinload

from app.core.security import (
    hash_password, verify_password,
    create_access_token, create_refresh_token,
    decode_token, hash_token
)
from app.core.config import settings
from app.models.user import User, RefreshToken, Role
from app.schemas.auth import RegisterRequest, LoginRequest, TokenResponse, UserInfo, ProfileUpdate


async def register_user(data: RegisterRequest, db: AsyncSession) -> User:
    # 检查重复
    result = await db.execute(
        select(User).where(
            or_(User.username == data.username, User.email == data.email)
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="用户名或邮箱已存在")
    if data.phone and await db.scalar(select(User.id).where(User.phone == data.phone)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该手机号已被使用")

    default_role = await db.scalar(select(Role).where(Role.name == "student"))
    user = User(
        username=data.username,
        email=data.email,
        phone=data.phone,
        password_hash=hash_password(data.password),
        roles=[default_role] if default_role else [],
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


async def login_user(data: LoginRequest, db: AsyncSession) -> TokenResponse:
    result = await db.execute(
        select(User)
        .where(or_(
            User.username == data.username,
            User.email == data.username,
            User.phone == data.username,
        ))
        .options(selectinload(User.roles))
    )
    user = result.scalar_one_or_none()

    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="账号已禁用")

    # 将 roles/permissions 写入 JWT，其他服务可本地验证无需调用 auth-service
    permissions = list({
        f"{perm.resource}:{perm.action}"
        for role in user.roles
        for perm in role.permissions
    })
    payload = {
        "sub": str(user.id),
        "roles": [r.name for r in user.roles],
        "permissions": permissions,
    }
    access_token = create_access_token(payload)
    refresh_token = create_refresh_token(payload)

    # 存储 refresh_token 哈希
    token_obj = RefreshToken(
        user_id=user.id,
        token_hash=hash_token(refresh_token),
        expires_at=datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )
    db.add(token_obj)
    await db.commit()

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


async def refresh_access_token(refresh_token: str, db: AsyncSession) -> TokenResponse:
    from jose import JWTError
    try:
        payload = decode_token(refresh_token)
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="无效的 token 类型")
        user_id = payload.get("sub")
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token 验证失败")

    token_hash = hash_token(refresh_token)
    result = await db.execute(
        select(RefreshToken).where(
            RefreshToken.token_hash == token_hash,
            RefreshToken.user_id == user_id,
        )
    )
    token_obj = result.scalar_one_or_none()
    if not token_obj or token_obj.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token 已过期或无效")

    # 轮换 refresh_token，重新加载用户权限写入新 token
    await db.delete(token_obj)
    user_result = await db.execute(
        select(User).where(User.id == user_id).options(selectinload(User.roles))
    )
    user = user_result.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户不存在或已禁用")
    permissions = list({
        f"{perm.resource}:{perm.action}"
        for role in user.roles
        for perm in role.permissions
    })
    new_payload = {"sub": user_id, "roles": [r.name for r in user.roles], "permissions": permissions}
    new_access = create_access_token(new_payload)
    new_refresh = create_refresh_token(new_payload)
    new_token_obj = RefreshToken(
        user_id=user_id,
        token_hash=hash_token(new_refresh),
        expires_at=datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )
    db.add(new_token_obj)
    await db.commit()

    return TokenResponse(
        access_token=new_access,
        refresh_token=new_refresh,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


async def logout_user(refresh_token: str, db: AsyncSession) -> None:
    token_hash = hash_token(refresh_token)
    result = await db.execute(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    )
    token_obj = result.scalar_one_or_none()
    if token_obj:
        await db.delete(token_obj)
        await db.commit()


def build_user_info(user: User) -> UserInfo:
    permissions = list({
        f"{perm.resource}:{perm.action}"
        for role in user.roles
        for perm in role.permissions
    })
    return UserInfo(
        id=str(user.id),
        username=user.username,
        real_name=user.real_name,
        email=user.email,
        phone=user.phone,
        avatar=user.avatar,
        enrollment_year=user.enrollment_year,
        is_active=user.is_active,
        roles=[role.name for role in user.roles],
        permissions=permissions,
    )


async def update_profile(user: User, data: ProfileUpdate, db: AsyncSession) -> UserInfo:
    """当前登录用户修改自己的基础信息"""
    payload = data.model_dump(exclude_unset=True)

    if "email" in payload and payload["email"] and payload["email"] != user.email:
        exists = await db.scalar(
            select(User.id).where(User.email == payload["email"], User.id != user.id)
        )
        if exists:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该邮箱已被其他用户使用")

    if "phone" in payload:
        phone = payload["phone"] or None
        payload["phone"] = phone
        if phone and phone != user.phone:
            exists = await db.scalar(
                select(User.id).where(User.phone == phone, User.id != user.id)
            )
            if exists:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该手机号已被其他用户使用")

    for field in ("real_name", "email", "phone", "enrollment_year"):
        if field in payload:
            setattr(user, field, payload[field])

    await db.commit()
    await db.refresh(user)
    return build_user_info(user)

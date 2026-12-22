import uuid

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.core.security import hash_password
from app.models.user import User, Role, Permission
from app.schemas.user import UserCreate, UserUpdate, UserAssignRoles, RoleCreate, RoleUpdatePermissions, PageResult, ResetPassword


# ===== 用户管理 =====

async def list_users(db: AsyncSession, page: int = 1, page_size: int = 20, keyword: str | None = None) -> PageResult:
    query = select(User).options(selectinload(User.roles))
    if keyword:
        query = query.where(
            User.username.ilike(f"%{keyword}%") | User.email.ilike(f"%{keyword}%")
        )
    total = await db.scalar(select(func.count()).select_from(query.subquery()))
    result = await db.execute(query.offset((page - 1) * page_size).limit(page_size))
    users = result.scalars().all()
    return PageResult(items=list(users), total=total, page=page, page_size=page_size)


async def create_user(data: UserCreate, db: AsyncSession) -> User:
    if await db.scalar(select(User.id).where(User.username == data.username)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="用户名已存在")
    if await db.scalar(select(User.id).where(User.email == data.email)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该邮箱已被其他用户使用")
    if data.phone and await db.scalar(select(User.id).where(User.phone == data.phone)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该手机号已被其他用户使用")

    user = User(
        username=data.username,
        email=data.email,
        real_name=data.real_name,
        phone=data.phone,
        password_hash=hash_password(data.password),
        enrollment_year=data.enrollment_year,
    )
    if data.role_ids:
        roles_result = await db.execute(select(Role).where(Role.id.in_(data.role_ids)))
        user.roles = list(roles_result.scalars().all())
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


async def update_user(user_id: uuid.UUID, data: UserUpdate, db: AsyncSession) -> User:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="用户不存在")
    if data.email and data.email != user.email:
        if await db.scalar(select(User.id).where(User.email == data.email, User.id != user_id)):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该邮箱已被其他用户使用")
    if data.phone and data.phone != user.phone:
        if await db.scalar(select(User.id).where(User.phone == data.phone, User.id != user_id)):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该手机号已被其他用户使用")
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(user, field, value)
    await db.commit()
    await db.refresh(user)
    return user


async def delete_user(user_id: uuid.UUID, db: AsyncSession) -> None:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="用户不存在")
    await db.delete(user)
    await db.commit()


async def assign_roles(user_id: uuid.UUID, data: UserAssignRoles, db: AsyncSession) -> User:
    result = await db.execute(
        select(User).where(User.id == user_id).options(selectinload(User.roles))
    )
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="用户不存在")
    roles_result = await db.execute(select(Role).where(Role.id.in_(data.role_ids)))
    user.roles = list(roles_result.scalars().all())
    await db.commit()
    await db.refresh(user)
    return user


async def reset_password(user_id: uuid.UUID, data: ResetPassword, db: AsyncSession) -> None:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="用户不存在")
    user.password_hash = hash_password(data.new_password)
    await db.commit()


async def batch_get_users(ids: list[uuid.UUID], db: AsyncSession) -> list[User]:
    result = await db.execute(select(User).where(User.id.in_(ids)))
    return list(result.scalars().all())


# ===== 角色管理 =====

async def list_roles(db: AsyncSession) -> list[Role]:
    result = await db.execute(select(Role).options(selectinload(Role.permissions)))
    return list(result.scalars().all())


async def create_role(data: RoleCreate, db: AsyncSession) -> Role:
    existing = await db.scalar(select(Role).where(Role.name == data.name))
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="角色名已存在")
    role = Role(name=data.name, display_name=data.display_name, description=data.description)
    db.add(role)
    await db.commit()
    await db.refresh(role)
    return role


async def update_role_permissions(role_id: uuid.UUID, data: RoleUpdatePermissions, db: AsyncSession) -> Role:
    result = await db.execute(
        select(Role).where(Role.id == role_id).options(selectinload(Role.permissions))
    )
    role = result.scalar_one_or_none()
    if not role:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="角色不存在")
    perms_result = await db.execute(select(Permission).where(Permission.id.in_(data.permission_ids)))
    role.permissions = list(perms_result.scalars().all())
    await db.commit()
    await db.refresh(role)
    return role


async def delete_role(role_id: uuid.UUID, db: AsyncSession) -> None:
    result = await db.execute(select(Role).where(Role.id == role_id))
    role = result.scalar_one_or_none()
    if not role:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="角色不存在")
    if role.is_system:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="系统内置角色不可删除")
    await db.delete(role)
    await db.commit()


# ===== 权限管理 =====

async def list_permissions(db: AsyncSession) -> list[Permission]:
    result = await db.execute(select(Permission))
    return list(result.scalars().all())

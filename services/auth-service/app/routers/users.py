import uuid

from typing import List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import get_db
from app.core.deps import require_permission
from app.schemas.user import UserSchema, UserCreate, UserUpdate, UserAssignRoles, PageResult, ResetPassword, UserBriefSchema
from app.services import user_service

router = APIRouter(prefix="/users", tags=["用户管理"])


@router.get("", response_model=PageResult, summary="用户列表")
async def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    keyword: str | None = None,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("user", "read")),
):
    return await user_service.list_users(db, page, page_size, keyword)


@router.post("", response_model=UserSchema, summary="创建用户")
async def create_user(
    data: UserCreate,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("user", "create")),
):
    return await user_service.create_user(data, db)


@router.put("/{user_id}", response_model=UserSchema, summary="更新用户")
async def update_user(
    user_id: uuid.UUID,
    data: UserUpdate,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("user", "update")),
):
    return await user_service.update_user(user_id, data, db)


@router.delete("/{user_id}", summary="删除用户")
async def delete_user(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("user", "delete")),
):
    await user_service.delete_user(user_id, db)
    return {"message": "删除成功"}


@router.post("/{user_id}/roles", response_model=UserSchema, summary="分配角色")
async def assign_roles(
    user_id: uuid.UUID,
    data: UserAssignRoles,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("user", "update")),
):
    return await user_service.assign_roles(user_id, data, db)


@router.post("/{user_id}/reset-password", summary="重置密码")
async def reset_password(
    user_id: uuid.UUID,
    data: ResetPassword,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("user", "update")),
):
    await user_service.reset_password(user_id, data, db)
    return {"message": "密码重置成功"}


@router.get("/info", response_model=List[UserBriefSchema], summary="批量查询用户信息")
async def batch_get_users(
    ids: str = Query(..., description="逗号分隔的用户ID列表"),
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("user", "read")),
):
    id_list = [uuid.UUID(i.strip()) for i in ids.split(",") if i.strip()]
    users = await user_service.batch_get_users(id_list, db)
    return [UserBriefSchema.model_validate(u) for u in users]

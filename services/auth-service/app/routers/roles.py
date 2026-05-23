import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import get_db
from app.core.deps import require_permission
from app.schemas.user import RoleSchema, RoleCreate, RoleUpdatePermissions, PermissionSchema
from app.services import user_service

router = APIRouter(prefix="/roles", tags=["角色权限管理"])


@router.get("", response_model=list[RoleSchema], summary="角色列表")
async def list_roles(
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("role", "read")),
):
    return await user_service.list_roles(db)


@router.post("", response_model=RoleSchema, summary="创建角色")
async def create_role(
    data: RoleCreate,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("role", "create")),
):
    return await user_service.create_role(data, db)


@router.put("/{role_id}/permissions", response_model=RoleSchema, summary="分配权限")
async def update_permissions(
    role_id: uuid.UUID,
    data: RoleUpdatePermissions,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("role", "update")),
):
    return await user_service.update_role_permissions(role_id, data, db)


@router.delete("/{role_id}", summary="删除角色")
async def delete_role(
    role_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("role", "delete")),
):
    await user_service.delete_role(role_id, db)
    return {"message": "删除成功"}


@router.get("/permissions", response_model=list[PermissionSchema], summary="权限列表")
async def list_permissions(
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("role", "read")),
):
    return await user_service.list_permissions(db)

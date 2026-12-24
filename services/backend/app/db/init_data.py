"""初始化超管账号、内置角色和权限"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.core.security import hash_password
from app.models.user import User, Role, Permission

# 所有系统权限定义
SYSTEM_PERMISSIONS = [
    ("user", "create"), ("user", "read"), ("user", "update"), ("user", "delete"),
    ("role", "create"), ("role", "read"), ("role", "update"), ("role", "delete"),
    ("school", "create"), ("school", "read"), ("school", "update"), ("school", "delete"),
    ("class", "create"), ("class", "read"), ("class", "update"), ("class", "delete"),
    ("score", "create"), ("score", "read"), ("score", "update"), ("score", "delete"),
    ("report", "read"), ("report", "export"),
    ("subject", "create"), ("subject", "read"), ("subject", "update"), ("subject", "delete"),
]

# 内置角色及权限映射
SYSTEM_ROLES = {
    "super_admin": {
        "display_name": "超级管理员",
        "description": "拥有全平台所有权限",
        "is_system": True,
        "permissions": "all",
    },
    "school_admin": {
        "display_name": "学校管理员",
        "description": "管理本校数据、教师和班级",
        "is_system": True,
        "permissions": [
            "school:read", "school:update",
            "class:create", "class:read", "class:update", "class:delete",
            "user:read", "user:create", "user:update",
            "score:read", "report:read", "report:export",
        ],
    },
    "teacher": {
        "display_name": "教师",
        "description": "录入和查看所属班级成绩",
        "is_system": True,
        "permissions": [
            "class:read", "score:create", "score:read", "score:update",
            "report:read", "report:export",
        ],
    },
    "student": {
        "display_name": "学生",
        "description": "查看个人成绩报表",
        "is_system": True,
        "permissions": ["score:read", "report:read"],
    },
}


async def init_db(db: AsyncSession) -> None:
    # 创建权限
    perm_map: dict[str, Permission] = {}
    for resource, action in SYSTEM_PERMISSIONS:
        key = f"{resource}:{action}"
        existing = await db.scalar(
            select(Permission).where(Permission.resource == resource, Permission.action == action)
        )
        if not existing:
            perm = Permission(resource=resource, action=action, description=key)
            db.add(perm)
            await db.flush()
            perm_map[key] = perm
        else:
            perm_map[key] = existing

    # 创建角色
    role_map: dict[str, Role] = {}
    for role_name, role_data in SYSTEM_ROLES.items():
        existing = await db.scalar(select(Role).where(Role.name == role_name))
        if not existing:
            role = Role(
                name=role_name,
                display_name=role_data["display_name"],
                description=role_data["description"],
                is_system=role_data["is_system"],
            )
            if role_data["permissions"] == "all":
                role.permissions = list(perm_map.values())
            else:
                role.permissions = [perm_map[p] for p in role_data["permissions"] if p in perm_map]
            db.add(role)
            await db.flush()
            role_map[role_name] = role
        else:
            role_map[role_name] = existing

    # 创建超管账号
    admin = await db.scalar(select(User).where(User.username == settings.SUPER_ADMIN_USERNAME))
    if not admin:
        admin = User(
            username=settings.SUPER_ADMIN_USERNAME,
            email=settings.SUPER_ADMIN_EMAIL,
            password_hash=hash_password(settings.SUPER_ADMIN_PASSWORD),
            is_active=True,
        )
        admin.roles = [role_map["super_admin"]]
        db.add(admin)

    await db.commit()

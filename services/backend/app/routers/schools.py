import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import get_db
from app.core.deps import require_permission, get_current_user_dict
from app.schemas.school import SchoolSchema, SchoolCreate, SchoolUpdate, ClassSchema, ClassCreate, ClassUpdate, ClassWithSchoolSchema, TeacherSchoolBind, TeacherClassBind, StudentClassBind
from app.services import school_service

router = APIRouter(tags=["学校与班级管理"])


# ===== 学校 =====

@router.get("/schools", summary="学校列表")
async def list_schools(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    keyword: str | None = None,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("school", "read")),
):
    items, total = await school_service.list_schools(db, page, page_size, keyword)
    return {
        "items": [SchoolSchema.model_validate(item) for item in items],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.post("/schools", response_model=SchoolSchema, summary="创建学校")
async def create_school(
    data: SchoolCreate,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("school", "create")),
):
    return await school_service.create_school(data, db)


@router.put("/schools/{school_id}", response_model=SchoolSchema, summary="更新学校")
async def update_school(
    school_id: uuid.UUID,
    data: SchoolUpdate,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("school", "update")),
):
    return await school_service.update_school(school_id, data, db)


@router.delete("/schools/{school_id}", summary="删除学校")
async def delete_school(
    school_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("school", "delete")),
):
    await school_service.delete_school(school_id, db)
    return {"message": "删除成功"}


# ===== 班级 =====

@router.get("/schools/{school_id}/classes", response_model=list[ClassSchema], summary="班级列表")
async def list_classes(
    school_id: uuid.UUID,
    year: int | None = None,
    school_type: str | None = None,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("class", "read")),
):
    return await school_service.list_classes(school_id, db, year, school_type)


@router.post("/schools/{school_id}/classes", response_model=ClassSchema, summary="创建班级")
async def create_class(
    school_id: uuid.UUID,
    data: ClassCreate,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("class", "create")),
):
    return await school_service.create_class(school_id, data, db)


@router.put("/classes/{class_id}", response_model=ClassSchema, summary="更新班级")
async def update_class(
    class_id: uuid.UUID,
    data: ClassUpdate,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("class", "update")),
):
    return await school_service.update_class(class_id, data, db)


@router.delete("/classes/{class_id}", summary="删除班级")
async def delete_class(
    class_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("class", "delete")),
):
    await school_service.delete_class(class_id, db)
    return {"message": "删除成功"}


# ===== 教师-学校关联 =====

@router.post("/teachers/{teacher_id}/schools", summary="教师关联学校")
async def bind_teacher_school(
    teacher_id: uuid.UUID,
    data: TeacherSchoolBind,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("school", "update")),
):
    await school_service.bind_teacher_school(teacher_id, data.school_id, data.is_primary, db)
    return {"message": "关联成功"}


@router.delete("/teachers/{teacher_id}/schools/{school_id}", summary="解除教师学校关联")
async def unbind_teacher_school(
    teacher_id: uuid.UUID,
    school_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("school", "update")),
):
    await school_service.unbind_teacher_school(teacher_id, school_id, db)
    return {"message": "解绑成功"}


@router.get("/teachers/{teacher_id}/schools", response_model=list[SchoolSchema], summary="教师所属学校")
async def get_teacher_schools(
    teacher_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("class", "read")),
):
    return await school_service.get_teacher_schools(teacher_id, db)


# ===== 学生-班级关联 =====

@router.post("/classes/{class_id}/students", summary="学生加入班级")
async def add_student(
    class_id: uuid.UUID,
    data: StudentClassBind,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("class", "update")),
):
    await school_service.add_student_to_class(class_id, data.student_id, db)
    return {"message": "加入成功"}


@router.get("/classes/{class_id}/students", summary="班级学生列表")
async def get_class_students(
    class_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("class", "read")),
):
    students = await school_service.get_class_students(class_id, db)
    return [{"student_id": str(s.student_id), "joined_at": s.joined_at} for s in students]


@router.delete("/classes/{class_id}/students/{student_id}", summary="将学生移出班级")
async def remove_student(
    class_id: uuid.UUID,
    student_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("class", "update")),
):
    await school_service.remove_student_from_class(class_id, student_id, db)
    return {"message": "移出成功"}


async def _student_self_or_class_read(
    student_id: uuid.UUID,
    user: dict = Depends(get_current_user_dict),
):
    """学生可查看自己的班级；其他用户需 class:read 权限"""
    if user.get("id") == str(student_id):
        return user
    if "super_admin" in user.get("roles", []) or "class:read" in user.get("permissions", []):
        return user
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权限：class:read")


@router.get("/students/{student_id}/classes", response_model=list[ClassWithSchoolSchema], summary="学生所在班级列表")
async def get_student_classes(
    student_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(_student_self_or_class_read),
):
    rows = await school_service.get_student_classes(student_id, db)
    return [
        ClassWithSchoolSchema(
            **ClassSchema.model_validate(cls).model_dump(),
            school_name=school_name,
        )
        for cls, school_name in rows
    ]


# ===== 教师-班级关联 =====

@router.post("/teachers/{teacher_id}/classes", summary="教师绑定班级")
async def bind_teacher_class(
    teacher_id: uuid.UUID,
    data: TeacherClassBind,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("school", "update")),
):
    await school_service.bind_teacher_class(teacher_id, data.class_id, db)
    return {"message": "绑定成功"}


@router.delete("/teachers/{teacher_id}/classes/{class_id}", summary="教师解绑班级")
async def unbind_teacher_class(
    teacher_id: uuid.UUID,
    class_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("school", "update")),
):
    await school_service.unbind_teacher_class(teacher_id, class_id, db)
    return {"message": "解绑成功"}


@router.get("/teachers/{teacher_id}/classes", response_model=list[ClassSchema], summary="教师带领的班级")
async def get_teacher_classes(
    teacher_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("class", "read")),
):
    return await school_service.get_teacher_classes(teacher_id, db)

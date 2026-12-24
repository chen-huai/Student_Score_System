import uuid

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, insert, delete, update

from app.models.school import School, Class, teacher_schools, student_classes, teacher_classes
from app.schemas.school import SchoolCreate, SchoolUpdate, ClassCreate, ClassUpdate


# ===== 学校管理 =====

async def list_schools(db: AsyncSession, page: int, page_size: int, keyword: str | None):
    query = select(School)
    if keyword:
        query = query.where(School.name.ilike(f"%{keyword}%"))
    total = await db.scalar(select(func.count()).select_from(query.subquery()))
    result = await db.execute(query.offset((page - 1) * page_size).limit(page_size))
    return result.scalars().all(), total


async def get_school(school_id: uuid.UUID, db: AsyncSession) -> School:
    school = await db.scalar(select(School).where(School.id == school_id))
    if not school:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="学校不存在")
    return school


async def create_school(data: SchoolCreate, db: AsyncSession) -> School:
    school = School(**data.model_dump())
    db.add(school)
    await db.commit()
    await db.refresh(school)
    return school


async def update_school(school_id: uuid.UUID, data: SchoolUpdate, db: AsyncSession) -> School:
    school = await get_school(school_id, db)
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(school, field, value)
    await db.commit()
    await db.refresh(school)
    return school


async def delete_school(school_id: uuid.UUID, db: AsyncSession) -> None:
    school = await get_school(school_id, db)
    await db.delete(school)
    await db.commit()


# ===== 班级管理 =====

async def list_classes(school_id: uuid.UUID, db: AsyncSession, year: int | None, school_type: str | None):
    query = select(Class).where(Class.school_id == school_id)
    if year:
        query = query.where(Class.year == year)
    if school_type:
        query = query.where(Class.school_type == school_type)
    result = await db.execute(query.order_by(Class.year.asc(), Class.name.asc()))
    return result.scalars().all()


async def get_class(class_id: uuid.UUID, db: AsyncSession) -> Class:
    cls = await db.scalar(select(Class).where(Class.id == class_id))
    if not cls:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="班级不存在")
    return cls


async def create_class(school_id: uuid.UUID, data: ClassCreate, db: AsyncSession) -> Class:
    await get_school(school_id, db)
    cls = Class(school_id=school_id, **data.model_dump())
    db.add(cls)
    await db.commit()
    await db.refresh(cls)
    return cls


async def update_class(class_id: uuid.UUID, data: ClassUpdate, db: AsyncSession) -> Class:
    cls = await get_class(class_id, db)
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(cls, field, value)
    await db.commit()
    await db.refresh(cls)
    return cls


async def delete_class(class_id: uuid.UUID, db: AsyncSession) -> None:
    cls = await get_class(class_id, db)
    await db.delete(cls)
    await db.commit()


# ===== 教师-学校关联 =====

async def bind_teacher_school(teacher_id: uuid.UUID, school_id: uuid.UUID, is_primary: bool, db: AsyncSession):
    await get_school(school_id, db)
    # 检查是否已关联
    existing = await db.scalar(
        select(teacher_schools).where(
            teacher_schools.c.teacher_id == teacher_id,
            teacher_schools.c.school_id == school_id,
        )
    )
    if existing:
        return {"message": "已关联"}
    # 若设为主要学校，先清除旧的主要学校标记
    if is_primary:
        await db.execute(
            update(teacher_schools)
            .where(teacher_schools.c.teacher_id == teacher_id)
            .values(is_primary=False)
        )
    await db.execute(
        insert(teacher_schools).values(
            teacher_id=teacher_id, school_id=school_id, is_primary=is_primary
        )
    )
    await db.commit()


async def unbind_teacher_school(teacher_id: uuid.UUID, school_id: uuid.UUID, db: AsyncSession):
    await db.execute(
        delete(teacher_schools).where(
            teacher_schools.c.teacher_id == teacher_id,
            teacher_schools.c.school_id == school_id,
        )
    )
    await db.commit()


async def get_teacher_schools(teacher_id: uuid.UUID, db: AsyncSession):
    result = await db.execute(
        select(School)
        .join(teacher_schools, teacher_schools.c.school_id == School.id)
        .where(teacher_schools.c.teacher_id == teacher_id)
    )
    return result.scalars().all()


# ===== 学生-班级关联 =====

async def add_student_to_class(class_id: uuid.UUID, student_id: uuid.UUID, db: AsyncSession):
    await get_class(class_id, db)
    # 检查是否已在该班级
    existing = await db.scalar(
        select(student_classes).where(
            student_classes.c.student_id == student_id,
            student_classes.c.class_id == class_id,
        )
    )
    if existing:
        return
    await db.execute(
        insert(student_classes).values(
            student_id=student_id, class_id=class_id, is_current=True
        )
    )
    await db.commit()


async def remove_student_from_class(class_id: uuid.UUID, student_id: uuid.UUID, db: AsyncSession):
    await db.execute(
        delete(student_classes).where(
            student_classes.c.class_id == class_id,
            student_classes.c.student_id == student_id,
        )
    )
    await db.commit()


async def get_class_students(class_id: uuid.UUID, db: AsyncSession):
    result = await db.execute(
        select(student_classes.c.student_id, student_classes.c.joined_at)
        .where(student_classes.c.class_id == class_id)
    )
    return result.all()


async def get_student_classes(student_id: uuid.UUID, db: AsyncSession):
    result = await db.execute(
        select(Class, School.name)
        .join(student_classes, student_classes.c.class_id == Class.id)
        .join(School, School.id == Class.school_id)
        .where(student_classes.c.student_id == student_id)
        .order_by(Class.year.asc(), Class.name.asc())
    )
    return result.all()


# ===== 教师-班级关联 =====

async def bind_teacher_class(teacher_id: uuid.UUID, class_id: uuid.UUID, db: AsyncSession):
    await get_class(class_id, db)
    existing = await db.scalar(
        select(teacher_classes).where(
            teacher_classes.c.teacher_id == teacher_id,
            teacher_classes.c.class_id == class_id,
        )
    )
    if existing:
        return
    await db.execute(
        insert(teacher_classes).values(teacher_id=teacher_id, class_id=class_id)
    )
    await db.commit()


async def unbind_teacher_class(teacher_id: uuid.UUID, class_id: uuid.UUID, db: AsyncSession):
    await db.execute(
        delete(teacher_classes).where(
            teacher_classes.c.teacher_id == teacher_id,
            teacher_classes.c.class_id == class_id,
        )
    )
    await db.commit()


async def get_teacher_classes(teacher_id: uuid.UUID, db: AsyncSession) -> list[Class]:
    result = await db.execute(
        select(Class)
        .join(teacher_classes, teacher_classes.c.class_id == Class.id)
        .where(teacher_classes.c.teacher_id == teacher_id)
    )
    return list(result.scalars().all())

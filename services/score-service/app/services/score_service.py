import uuid
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, update
from sqlalchemy.orm import selectinload

from app.models.score import Subject, Semester, Score
from app.schemas.score import SubjectCreate, SemesterCreate, ScoreCreate, ScoreUpdate, ScoreBatchCreate


# ===== 学科管理 =====

async def list_subjects(db: AsyncSession) -> list[Subject]:
    result = await db.execute(select(Subject))
    return list(result.scalars().all())


async def create_subject(data: SubjectCreate, db: AsyncSession) -> Subject:
    existing = await db.scalar(select(Subject).where(Subject.name == data.name))
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="学科已存在")
    subject = Subject(**data.model_dump())
    db.add(subject)
    await db.commit()
    await db.refresh(subject)
    return subject


async def update_subject(subject_id: uuid.UUID, data: SubjectCreate, db: AsyncSession) -> Subject:
    subject = await db.scalar(select(Subject).where(Subject.id == subject_id))
    if not subject:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="学科不存在")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(subject, field, value)
    await db.commit()
    await db.refresh(subject)
    return subject


async def delete_subject(subject_id: uuid.UUID, db: AsyncSession):
    subject = await db.scalar(select(Subject).where(Subject.id == subject_id))
    if not subject:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="学科不存在")
    await db.delete(subject)
    await db.commit()


# ===== 学期管理 =====

async def list_semesters(db: AsyncSession) -> list[Semester]:
    result = await db.execute(select(Semester).order_by(Semester.year.asc(), Semester.term.asc()))
    return list(result.scalars().all())


async def create_semester(data: SemesterCreate, db: AsyncSession) -> Semester:
    existing = await db.scalar(
        select(Semester).where(Semester.year == data.year, Semester.term == data.term)
    )
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="学期已存在")
    semester = Semester(**data.model_dump())
    db.add(semester)
    await db.commit()
    await db.refresh(semester)
    return semester


# ===== 成绩管理 =====

async def create_score(data: ScoreCreate, teacher_id: uuid.UUID, db: AsyncSession) -> Score:
    # 同一学生同一学期同一科目同一考试类型只能有一条成绩
    existing = await db.scalar(
        select(Score).where(
            Score.student_id == data.student_id,
            Score.subject_id == data.subject_id,
            Score.semester_id == data.semester_id,
            Score.exam_type == data.exam_type,
            Score.exam_date == data.exam_date,
        )
    )
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该学期该科目该考试类型成绩已存在，请使用更新接口")

    score = Score(**data.model_dump(), teacher_id=teacher_id)
    db.add(score)
    await db.commit()
    # 重新查询以加载关联对象
    score = await db.scalar(
        select(Score).where(Score.id == score.id)
        .options(selectinload(Score.subject), selectinload(Score.semester))
    )
    return score


async def batch_create_scores(data: ScoreBatchCreate, teacher_id: uuid.UUID, db: AsyncSession) -> list[Score]:
    created_ids = []
    for item in data.scores:
        score = Score(**item.model_dump(), teacher_id=teacher_id)
        db.add(score)
        created_ids.append(score)
    await db.flush()
    # 批量录入完成后统一更新排名（按班级+学科+学期去重）
    groups = set((s.class_id, s.subject_id, s.semester_id) for s in created_ids)
    score_ids = [s.id for s in created_ids]
    await db.commit()
    for class_id, subject_id, semester_id in groups:
        await _update_class_ranks(class_id, subject_id, semester_id, db)
    await db.commit()
    # 重新查询以加载关联对象
    result = await db.execute(
        select(Score).where(Score.id.in_(score_ids))
        .options(selectinload(Score.subject), selectinload(Score.semester))
    )
    return list(result.scalars().all())


async def update_score(score_id: uuid.UUID, data: ScoreUpdate, db: AsyncSession) -> Score:
    score = await db.scalar(
        select(Score).where(Score.id == score_id).options(selectinload(Score.subject), selectinload(Score.semester))
    )
    if not score:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="成绩不存在")
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(score, field, value)
    await db.flush()
    await _update_class_ranks(score.class_id, score.subject_id, score.semester_id, db)
    await db.commit()
    # 重新查询以加载关联对象
    score = await db.scalar(
        select(Score).where(Score.id == score.id)
        .options(selectinload(Score.subject), selectinload(Score.semester))
    )
    return score


async def delete_score(score_id: uuid.UUID, db: AsyncSession):
    score = await db.scalar(select(Score).where(Score.id == score_id))
    if not score:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="成绩不存在")
    class_id, subject_id, semester_id = score.class_id, score.subject_id, score.semester_id
    await db.delete(score)
    await db.flush()
    await _update_class_ranks(class_id, subject_id, semester_id, db)
    await db.commit()


async def get_student_scores(
    student_id: uuid.UUID, db: AsyncSession,
    semester_id: uuid.UUID | None = None,
    subject_id: uuid.UUID | None = None,
    page: int = 1, page_size: int = 50,
):
    query = select(Score).where(Score.student_id == student_id)
    if semester_id:
        query = query.where(Score.semester_id == semester_id)
    if subject_id:
        query = query.where(Score.subject_id == subject_id)
    query = query.options(selectinload(Score.subject), selectinload(Score.semester))

    total = await db.scalar(select(func.count()).select_from(query.subquery()))
    result = await db.execute(query.offset((page - 1) * page_size).limit(page_size))
    return result.scalars().all(), total


async def get_class_scores(
    class_id: uuid.UUID, db: AsyncSession,
    semester_id: uuid.UUID | None = None,
    subject_id: uuid.UUID | None = None,
    page: int = 1, page_size: int = 50,
):
    query = select(Score).where(Score.class_id == class_id)
    if semester_id:
        query = query.where(Score.semester_id == semester_id)
    if subject_id:
        query = query.where(Score.subject_id == subject_id)
    query = query.options(selectinload(Score.subject), selectinload(Score.semester))

    total = await db.scalar(select(func.count()).select_from(query.subquery()))
    result = await db.execute(query.offset((page - 1) * page_size).limit(page_size))
    return result.scalars().all(), total


async def recalculate_ranks(class_id: uuid.UUID, subject_id: uuid.UUID, semester_id: uuid.UUID, db: AsyncSession):
    """公开接口：手动触发排名计算并提交"""
    await _update_class_ranks(class_id, subject_id, semester_id, db)
    await db.commit()


async def _update_class_ranks(class_id: uuid.UUID, subject_id: uuid.UUID, semester_id: uuid.UUID, db: AsyncSession):
    """重新计算班级内某科目某学期的排名（不自动 commit）"""
    result = await db.execute(
        select(Score.id, Score.score)
        .where(Score.class_id == class_id, Score.subject_id == subject_id, Score.semester_id == semester_id)
        .order_by(Score.score.desc())
    )
    rows = result.all()
    for rank, row in enumerate(rows, start=1):
        await db.execute(update(Score).where(Score.id == row.id).values(rank_in_class=rank))

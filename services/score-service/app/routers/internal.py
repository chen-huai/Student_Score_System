"""供 report-service 内部调用的成绩查询接口"""
from fastapi import APIRouter, Header, HTTPException, status, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
import uuid

from app.core.config import settings
from app.db.base import get_db
from app.models.score import Score

router = APIRouter(prefix="/scores/internal", tags=["内部接口"])


def _check_key(x_internal_key: str | None = Header(default=None)):
    if x_internal_key != settings.INTERNAL_API_KEY:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无效的内部密钥")


@router.get("", summary="内部成绩查询")
async def internal_scores(
    student_id: str | None = Query(None),
    class_id: str | None = Query(None),
    semester_id: str | None = Query(None),
    page_size: int = Query(500, le=2000),
    db: AsyncSession = Depends(get_db),
    _=Depends(_check_key),
):
    query = select(Score).options(selectinload(Score.subject), selectinload(Score.semester))
    if student_id:
        query = query.where(Score.student_id == uuid.UUID(student_id))
    if class_id:
        query = query.where(Score.class_id == uuid.UUID(class_id))
    if semester_id:
        query = query.where(Score.semester_id == uuid.UUID(semester_id))
    query = query.limit(page_size)
    result = await db.execute(query)
    scores = result.scalars().all()

    items = []
    for s in scores:
        items.append({
            "id": str(s.id),
            "student_id": str(s.student_id),
            "class_id": str(s.class_id),
            "subject_id": str(s.subject_id),
            "semester_id": str(s.semester_id),
            "score": float(s.score),
            "rank_in_class": s.rank_in_class,
            "subject": {"name": s.subject.name} if s.subject else None,
            "semester": {"year": s.semester.year, "term": s.semester.term} if s.semester else None,
        })
    return {"items": items}

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_permission
from app.db.base import get_db
from app.services import report_service

router = APIRouter(prefix="/reports", tags=["统计报表"])


@router.get("/student/{student_id}", summary="学生个人报表")
async def student_report(
    student_id: str,
    semester_id: str | None = Query(None),
    subject_id: str | None = Query(None),
    exam_type: str | None = Query(None),
    start_date: str | None = Query(None),
    end_date: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_permission("report", "read")),
):
    return await report_service.get_student_report(
        student_id, semester_id,
        subject_id=subject_id, exam_type=exam_type,
        start_date=start_date, end_date=end_date, db=db,
    )


@router.get("/class/{class_id}", summary="班级报表")
async def class_report(
    class_id: str,
    semester_id: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("report", "read")),
):
    return await report_service.get_class_report(class_id, semester_id, db=db)

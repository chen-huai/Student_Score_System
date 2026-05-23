from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse

from app.core.deps import require_permission
from app.services import report_service

router = APIRouter(prefix="/reports", tags=["统计报表"])


@router.get("/student/{student_id}", summary="学生个人报表")
async def student_report(
    student_id: str,
    semester_id: str | None = Query(None),
    user: dict = Depends(require_permission("report", "read")),
):
    return await report_service.get_student_report(student_id, semester_id)


@router.get("/class/{class_id}", summary="班级报表")
async def class_report(
    class_id: str,
    semester_id: str | None = Query(None),
    _=Depends(require_permission("report", "read")),
):
    return await report_service.get_class_report(class_id, semester_id)

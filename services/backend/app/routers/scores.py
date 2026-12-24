import uuid
from datetime import date
from io import BytesIO
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import get_db
from app.core.deps import require_permission, get_current_user_dict
from app.schemas.score import (
    SubjectSchema, SubjectCreate,
    SemesterSchema, SemesterCreate,
    ScoreSchema, ScoreCreate, ScoreBatchCreate, ScoreUpdate, PageResult
)
from app.services import score_service

router = APIRouter(tags=["成绩管理"])


# ===== 学科 =====

@router.get("/subjects", response_model=list[SubjectSchema], summary="学科列表")
async def list_subjects(
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user_dict),
):
    return await score_service.list_subjects(db)


@router.post("/subjects", response_model=SubjectSchema, summary="创建学科")
async def create_subject(
    data: SubjectCreate,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("subject", "create")),
):
    return await score_service.create_subject(data, db)


@router.put("/subjects/{subject_id}", response_model=SubjectSchema, summary="更新学科")
async def update_subject(
    subject_id: uuid.UUID,
    data: SubjectCreate,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("subject", "update")),
):
    return await score_service.update_subject(subject_id, data, db)


@router.delete("/subjects/{subject_id}", summary="删除学科")
async def delete_subject(
    subject_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("subject", "delete")),
):
    await score_service.delete_subject(subject_id, db)
    return {"message": "删除成功"}


# ===== 学期 =====

@router.get("/semesters", response_model=list[SemesterSchema], summary="学期列表")
async def list_semesters(db: AsyncSession = Depends(get_db), _=Depends(get_current_user_dict)):
    return await score_service.list_semesters(db)


@router.post("/semesters", response_model=SemesterSchema, summary="创建学期")
async def create_semester(
    data: SemesterCreate,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("subject", "create")),
):
    return await score_service.create_semester(data, db)


# ===== 成绩 =====

@router.post("/scores", response_model=ScoreSchema, summary="录入成绩")
async def create_score(
    data: ScoreCreate,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_permission("score", "create")),
):
    teacher_id = uuid.UUID(user["id"])
    return await score_service.create_score(data, teacher_id, db)


@router.post("/scores/batch", response_model=list[ScoreSchema], summary="批量录入成绩")
async def batch_create_scores(
    data: ScoreBatchCreate,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_permission("score", "create")),
):
    teacher_id = uuid.UUID(user["id"])
    return await score_service.batch_create_scores(data, teacher_id, db)


@router.put("/scores/{score_id}", response_model=ScoreSchema, summary="修改成绩")
async def update_score(
    score_id: uuid.UUID,
    data: ScoreUpdate,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("score", "update")),
):
    return await score_service.update_score(score_id, data, db)


@router.delete("/scores/{score_id}", summary="删除成绩")
async def delete_score(
    score_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("score", "delete")),
):
    await score_service.delete_score(score_id, db)
    return {"message": "删除成功"}


@router.post("/scores/recalculate-ranks", summary="手动触发排名计算")
async def recalculate_ranks(
    class_id: uuid.UUID,
    subject_id: uuid.UUID,
    semester_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("score", "update")),
):
    """批量录入成绩后可调用此接口更新班级排名"""
    await score_service.recalculate_ranks(class_id, subject_id, semester_id, db)
    return {"message": "排名计算完成"}


@router.get("/scores/student/{student_id}", response_model=PageResult, summary="学生成绩列表")
async def get_student_scores(
    student_id: uuid.UUID,
    semester_id: uuid.UUID | None = None,
    subject_id: uuid.UUID | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("score", "read")),
):
    items, total = await score_service.get_student_scores(student_id, db, semester_id, subject_id, page, page_size)
    return PageResult(items=list(items), total=total, page=page, page_size=page_size)


@router.get("/scores/import-template", summary="下载成绩导入模板")
async def download_import_template(
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_permission("score", "create")),
):
    subjects = await score_service.list_subjects(db)
    semesters = await score_service.list_semesters(db)
    class_labels, students = await score_service.get_import_template_roster(user, db)
    content = score_service.build_import_template(subjects, semesters, class_labels, students)
    return StreamingResponse(
        BytesIO(content),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote('成绩导入模板.xlsx')}"},
    )


@router.post("/scores/import", summary="Excel 批量导入成绩")
async def import_scores(
    file: UploadFile = File(...),
    class_id: uuid.UUID | None = Form(None),
    subject_id: uuid.UUID | None = Form(None),
    semester_id: uuid.UUID | None = Form(None),
    exam_type: str | None = Form(None),
    exam_date: date | None = Form(None),
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_permission("score", "create")),
):
    if not file.filename or not file.filename.lower().endswith((".xlsx", ".xlsm")):
        raise HTTPException(status_code=400, detail="请上传 .xlsx 格式的 Excel 文件")
    content = await file.read()
    return await score_service.import_scores_from_excel(
        content, class_id, subject_id, semester_id, exam_type, exam_date,
        uuid.UUID(user["id"]), db,
    )


@router.get("/scores/class/{class_id}/export", summary="导出班级成绩 Excel")
async def export_class_scores(
    class_id: uuid.UUID,
    semester_id: uuid.UUID | None = None,
    subject_id: uuid.UUID | None = None,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("report", "export")),
):
    content, filename = await score_service.export_class_scores_xlsx(
        class_id, db, semester_id=semester_id, subject_id=subject_id
    )
    return StreamingResponse(
        BytesIO(content),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"},
    )


@router.get("/scores/class/{class_id}", response_model=PageResult, summary="班级成绩列表")
async def get_class_scores(
    class_id: uuid.UUID,
    semester_id: uuid.UUID | None = None,
    subject_id: uuid.UUID | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=2000),
    db: AsyncSession = Depends(get_db),
    _=Depends(require_permission("score", "read")),
):
    items, total = await score_service.get_class_scores(class_id, db, semester_id, subject_id, page, page_size)
    return PageResult(items=list(items), total=total, page=page, page_size=page_size)

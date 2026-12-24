import uuid
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from io import BytesIO

from fastapi import HTTPException, status
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.utils.datetime import from_excel
from openpyxl.worksheet.datavalidation import DataValidation
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, update, or_
from sqlalchemy.orm import selectinload

from app.models.score import Subject, Semester, Score
from app.models.user import User, Role, user_roles
from app.models.school import student_classes, Class, School, teacher_classes
from app.schemas.score import SubjectCreate, SemesterCreate, ScoreCreate, ScoreUpdate, ScoreBatchCreate


GRADE_LABELS = {
    1: "一年级", 2: "二年级", 3: "三年级", 4: "四年级", 5: "五年级", 6: "六年级",
    7: "初一", 8: "初二", 9: "初三",
    10: "高一", 11: "高二", 12: "高三",
}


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


async def export_class_scores_xlsx(
    class_id: uuid.UUID, db: AsyncSession,
    semester_id: uuid.UUID | None = None,
    subject_id: uuid.UUID | None = None,
) -> tuple[bytes, str]:
    """导出班级成绩明细为 Excel(.xlsx)"""
    query = select(Score).where(Score.class_id == class_id)
    if semester_id:
        query = query.where(Score.semester_id == semester_id)
    if subject_id:
        query = query.where(Score.subject_id == subject_id)
    query = query.options(selectinload(Score.subject), selectinload(Score.semester)).order_by(
        Score.exam_date.asc().nulls_last(),
        Score.subject_id.asc(),
        Score.student_id.asc(),
    )
    result = await db.execute(query)
    scores = list(result.scalars().all())

    # 直接查询用户表获取学生姓名/用户名
    user_map: dict[str, dict] = {}
    student_ids = sorted({s.student_id for s in scores})
    if student_ids:
        users_result = await db.execute(select(User).where(User.id.in_(student_ids)))
        for u in users_result.scalars().all():
            user_map[str(u.id)] = {
                "id": str(u.id),
                "username": u.username,
                "real_name": u.real_name,
            }

    wb = Workbook()
    ws = wb.active
    ws.title = "班级成绩"

    headers = ["学生姓名", "用户名", "学科", "学期", "考试类型", "考试日期", "成绩", "班级排名", "备注"]
    ws.append(headers)

    header_fill = PatternFill("solid", fgColor="DDEBF7")
    thin = Side(style="thin", color="BFBFBF")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    for col in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col)
        cell.font = Font(bold=True)
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border

    for s in scores:
        u = user_map.get(str(s.student_id), {})
        name = u.get("real_name") or u.get("username") or str(s.student_id)
        username = u.get("username") or ""
        subject_name = s.subject.name if s.subject else ""
        semester_name = ""
        if s.semester:
            grade = GRADE_LABELS.get(s.semester.year, f"{s.semester.year}年级")
            semester_name = f"{grade}{s.semester.term}学期"
        ws.append([
            name,
            username,
            subject_name,
            semester_name,
            s.exam_type or "",
            s.exam_date.isoformat() if s.exam_date else "",
            float(s.score),
            s.rank_in_class,
            s.note or "",
        ])

    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, max_col=len(headers)):
        for cell in row:
            cell.border = border
        row[6].alignment = Alignment(horizontal="center")
        row[7].alignment = Alignment(horizontal="center")

    widths = [14, 16, 10, 14, 12, 14, 10, 10, 24]
    for idx, width in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(idx)].width = width
    ws.freeze_panes = "A2"

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue(), "班级成绩.xlsx"


IMPORT_HEADERS = {
    "username": {"用户名", "账号", "学号", "username"},
    "class": {"班级", "班级名称", "class"},
    "subject": {"学科", "科目", "subject"},
    "semester": {"学期", "semester"},
    "exam_type": {"考试类型", "类型", "exam_type"},
    "exam_date": {"考试日期", "日期", "exam_date"},
    "score": {"成绩", "分数", "score"},
    "note": {"备注", "note"},
}

# 年级别名（用于解析 Excel 中的「学期」列）
GRADE_ALIASES = {
    1: ["一年级", "小学一年级", "1年级"],
    2: ["二年级", "小学二年级", "2年级"],
    3: ["三年级", "小学三年级", "3年级"],
    4: ["四年级", "小学四年级", "4年级"],
    5: ["五年级", "小学五年级", "5年级"],
    6: ["六年级", "小学六年级", "6年级"],
    7: ["初一", "七年级", "初中一年级", "7年级"],
    8: ["初二", "八年级", "初中二年级", "8年级"],
    9: ["初三", "九年级", "初中三年级", "9年级"],
    10: ["高一", "十年级", "高中一年级", "10年级"],
    11: ["高二", "十一年级", "高中二年级", "11年级"],
    12: ["高三", "十二年级", "高中三年级", "12年级"],
}

TERM_ALIASES = {
    "上": ["上", "上学期", "上期", "上册", "第一学期"],
    "下": ["下", "下学期", "下期", "下册", "第二学期"],
}


def _norm_text(value) -> str:
    text = "".join(str(value).split())
    for ch in ("·", "•", "-", "－", "_"):
        text = text.replace(ch, "")
    return text.lower()


def _build_semester_lookup(semesters: list[Semester]) -> dict[str, list[uuid.UUID]]:
    lookup: dict[str, list[uuid.UUID]] = {}
    for sem in semesters:
        grade_names = set(GRADE_ALIASES.get(sem.year, []))
        grade_names.add(f"{sem.year}年级")
        grade_names.add(str(sem.year))
        for grade_name in grade_names:
            for term_name in TERM_ALIASES.get(sem.term, [sem.term]):
                key = _norm_text(f"{grade_name}{term_name}")
                ids = lookup.setdefault(key, [])
                if sem.id not in ids:
                    ids.append(sem.id)
    return lookup


def _build_subject_lookup(subjects: list[Subject]) -> dict[str, list[uuid.UUID]]:
    lookup: dict[str, list[uuid.UUID]] = {}
    for subject in subjects:
        lookup.setdefault(_norm_text(subject.name), []).append(subject.id)
    return lookup


def _build_class_lookup(class_rows) -> dict[str, list[uuid.UUID]]:
    lookup: dict[str, list[uuid.UUID]] = {}
    for cls, school_name in class_rows:
        aliases = {
            cls.name,
            f"{cls.year}届{cls.name}",
            f"{cls.year}届{cls.school_type}{cls.name}",
            f"{cls.school_type}{cls.name}",
            f"{school_name}{cls.name}",
            f"{school_name}{cls.year}届{cls.school_type}{cls.name}",
            f"{school_name}{cls.year}届{cls.name}",
        }
        for alias in aliases:
            if not alias:
                continue
            ids = lookup.setdefault(_norm_text(alias), [])
            if cls.id not in ids:
                ids.append(cls.id)
    return lookup


def _parse_exam_date(value) -> date | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        try:
            parsed = from_excel(value)
            return parsed.date() if isinstance(parsed, datetime) else parsed
        except Exception:
            raise ValueError("考试日期格式不正确")
    text = str(value).strip()
    if not text:
        return None
    normalized = (
        text.replace("年", "-").replace("月", "-").replace("日", "")
        .replace("/", "-").replace(".", "-")
    )
    normalized = " ".join(normalized.split())
    for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%Y%m%d"):
        try:
            return datetime.strptime(normalized, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"考试日期格式不正确：{text}（示例：2026-11-10）")


EXAM_TYPE_OPTIONS = ["小测", "月考", "期中考", "期末考", "模拟考", "联考"]
TEMPLATE_DATA_ROWS = 2000


def _semester_label(sem: Semester) -> str:
    return f"{GRADE_LABELS.get(sem.year, f'{sem.year}年级')}{sem.term}学期"


async def get_import_template_roster(user: dict, db: AsyncSession) -> tuple[list[str], list[dict]]:
    """按当前用户权限返回可导入的班级标签和学生名单。

    - 超级管理员 / 学校管理员：全部班级、全部学生
    - 教师：自己管理的班级（teacher_classes 或担任班主任）及其中学生
    """
    roles = set(user.get("roles") or [])
    is_admin = bool(roles & {"super_admin", "school_admin"})
    uid = uuid.UUID(str(user["id"]))

    class_query = select(Class, School.name).join(School, Class.school_id == School.id)
    if not is_admin:
        managed_ids = select(teacher_classes.c.class_id).where(teacher_classes.c.teacher_id == uid)
        class_query = class_query.where(or_(Class.id.in_(managed_ids), Class.head_teacher_id == uid))
    class_rows = (await db.execute(class_query)).all()
    class_label_by_id = {
        cls.id: f"{school_name} · {cls.year}届 · {cls.school_type} · {cls.name}"
        for cls, school_name in class_rows
    }
    class_labels = sorted(set(class_label_by_id.values()))

    students: list[dict] = []
    if is_admin:
        member_rows = (await db.execute(
            select(User.id, User.username, User.real_name, student_classes.c.class_id)
            .join(student_classes, student_classes.c.student_id == User.id)
            .where(User.is_active.is_(True))
        )).all()
        student_role_rows = (await db.execute(
            select(User.id, User.username, User.real_name)
            .join(user_roles, user_roles.c.user_id == User.id)
            .join(Role, Role.id == user_roles.c.role_id)
            .where(Role.name == "student", User.is_active.is_(True))
        )).all()
        by_student: dict[uuid.UUID, dict] = {}
        for sid, username, real_name, cid in member_rows:
            entry = by_student.setdefault(
                sid, {"username": username, "real_name": real_name or "", "class_labels": []}
            )
            label = class_label_by_id.get(cid)
            if label and label not in entry["class_labels"]:
                entry["class_labels"].append(label)
        for sid, username, real_name in student_role_rows:
            entry = by_student.setdefault(
                sid, {"username": username, "real_name": real_name or "", "class_labels": []}
            )
            if real_name and not entry["real_name"]:
                entry["real_name"] = real_name
        for entry in by_student.values():
            for label in (entry["class_labels"] or [""]):
                students.append({
                    "username": entry["username"],
                    "real_name": entry["real_name"],
                    "class_label": label,
                })
    else:
        class_ids = list(class_label_by_id.keys())
        if class_ids:
            rows = (await db.execute(
                select(User.id, User.username, User.real_name, student_classes.c.class_id)
                .join(student_classes, student_classes.c.student_id == User.id)
                .where(student_classes.c.class_id.in_(class_ids), User.is_active.is_(True))
            )).all()
            seen: set[tuple[str, str]] = set()
            for _sid, username, real_name, cid in rows:
                label = class_label_by_id.get(cid, "")
                key = (username, label)
                if key in seen:
                    continue
                seen.add(key)
                students.append({
                    "username": username,
                    "real_name": real_name or "",
                    "class_label": label,
                })
    students.sort(key=lambda s: (s["class_label"], s["username"]))
    return class_labels, students


def build_import_template(
    subjects: list[Subject] | None = None,
    semesters: list[Semester] | None = None,
    class_labels: list[str] | None = None,
    students: list[dict] | None = None,
) -> bytes:
    """生成成绩导入模板(.xlsx)：学科/学期/考试类型/用户名/班级均带下拉选择"""
    subject_names = [s.name for s in (subjects or [])]
    semester_names = [_semester_label(s) for s in (semesters or [])]
    exam_types = list(EXAM_TYPE_OPTIONS)
    class_names = sorted(set(class_labels or []))
    students = students or []

    usernames: list[str] = []
    seen_usernames: set[str] = set()
    for stu in students:
        uname = stu.get("username") or ""
        if uname and uname not in seen_usernames:
            seen_usernames.add(uname)
            usernames.append(uname)

    wb = Workbook()
    ws = wb.active
    ws.title = "成绩导入"
    headers = ["用户名", "姓名", "班级", "学科", "学期", "考试类型", "考试日期", "成绩", "备注"]
    ws.append(headers)
    header_fill = PatternFill("solid", fgColor="DDEBF7")
    thin = Side(style="thin", color="BFBFBF")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    for col in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col)
        cell.font = Font(bold=True)
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border
    for idx, width in enumerate([16, 12, 26, 10, 14, 12, 14, 10, 24], start=1):
        ws.column_dimensions[get_column_letter(idx)].width = width
    ws.freeze_panes = "A2"

    # 隐藏的选项表，供下拉列表引用
    opt = wb.create_sheet("选项")
    opt.append(["学科", "学期", "考试类型", "用户名", "班级"])
    option_cols = [
        ("A", subject_names),
        ("B", semester_names),
        ("C", exam_types),
        ("D", usernames),
        ("E", class_names),
    ]
    max_len = max((len(items) for _, items in option_cols), default=0)
    for i in range(max_len):
        opt.append([
            items[i] if i < len(items) else None
            for _, items in option_cols
        ])
    opt.sheet_state = "hidden"

    def add_dropdown(sheet, col_letter: str, opt_col: str, items: list[str]):
        if not items:
            return
        dv = DataValidation(
            type="list",
            formula1=f"'选项'!${opt_col}$2:${opt_col}${1 + len(items)}",
            allow_blank=True,
            showErrorMessage=True,
            errorTitle="输入无效",
            error="请从下拉列表中选择",
        )
        sheet.add_data_validation(dv)
        dv.add(f"{col_letter}2:{col_letter}{TEMPLATE_DATA_ROWS}")

    def add_all_dropdowns(sheet):
        add_dropdown(sheet, "A", "D", usernames)    # 用户名
        add_dropdown(sheet, "C", "E", class_names)  # 班级
        add_dropdown(sheet, "D", "A", subject_names)    # 学科
        add_dropdown(sheet, "E", "B", semester_names)   # 学期
        add_dropdown(sheet, "F", "C", exam_types)       # 考试类型

    add_all_dropdowns(ws)

    # 选择用户名后自动带出姓名（仅供核对，导入时不使用）
    if students:
        for r in range(2, TEMPLATE_DATA_ROWS + 1):
            ws.cell(row=r, column=2).value = (
                f'=IF(A{r}="","",IFERROR(VLOOKUP(A{r},\'学生名单\'!$A:$C,2,FALSE),""))'
            )

    # 学生名单（当前账号可导入的学生）
    roster = wb.create_sheet("学生名单")
    roster.append(["用户名", "姓名", "班级"])
    for col in range(1, 4):
        cell = roster.cell(row=1, column=col)
        cell.font = Font(bold=True)
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border
    for stu in students:
        roster.append([
            stu.get("username") or "",
            stu.get("real_name") or "",
            stu.get("class_label") or "",
        ])
    roster.column_dimensions["A"].width = 18
    roster.column_dimensions["B"].width = 14
    roster.column_dimensions["C"].width = 40
    roster.freeze_panes = "A2"

    tip = wb.create_sheet("填写说明")
    tip_lines = [
        "1. 第一行表头请勿修改，必填列为「用户名」和「成绩」。",
        "2. 「学生名单」工作表列出当前账号可导入的学生：超级管理员/学校管理员为全部学生，教师为所管理班级的学生。",
        "3. 「用户名」「班级」「学科」「学期」「考试类型」均可在单元格下拉列表中选择；选择用户名后「姓名」会自动带出，仅供核对，不参与导入。",
        "4. 「班级」「学科」「学期」「考试类型」「考试日期」可按行分别填写，留空的列使用页面当前选择的值。",
        "5. 同一学生不同学科、不同学期、不同考试请分成多行填写，每行一条成绩。",
        "6. 「学期」示例：三年级上学期、三年级上、3上；「考试日期」示例：2026-11-10。",
        "7. 「班级」填写班级名称（如 二班）或完整名称（如 2024届·小学·二班）；重名时请填写完整名称。",
        "8. 「成绩」填写 0-999 的数字，最多保留一位小数；「备注」选填。",
        "9. 同一学生、学科、学期、考试类型、考试日期已存在成绩时，导入会更新原成绩。",
        "10. 未在页面选择任何批次信息时，请在每一行填写完整的班级、学科、学期、考试类型、考试日期。",
    ]
    for i, line in enumerate(tip_lines, start=1):
        tip.cell(row=i, column=1, value=line)
    tip.column_dimensions["A"].width = 100

    sample = wb.create_sheet("示例")
    sample.append(headers)
    for col in range(1, len(headers) + 1):
        cell = sample.cell(row=1, column=col)
        cell.font = Font(bold=True)
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
    sample_rows = [
        ["zhangsan", "张三", "2024届·小学·二班", "语文", "三年级上学期", "期中考", "2026-11-10", 92.5, ""],
        ["zhangsan", "张三", "2024届·小学·二班", "数学", "三年级上学期", "期中考", "2026-11-11", 88, ""],
        ["zhangsan", "张三", "2024届·小学·二班", "语文", "三年级下学期", "期末考", "2027-01-15", 95, ""],
    ]
    for row in sample_rows:
        sample.append(row)
    for idx, width in enumerate([16, 12, 26, 10, 14, 12, 14, 10, 24], start=1):
        sample.column_dimensions[get_column_letter(idx)].width = width
    add_all_dropdowns(sample)

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()

def _cell_str(row: tuple, idx: int | None) -> str:
    if idx is None or idx >= len(row):
        return ""
    value = row[idx]
    if value is None:
        return ""
    return str(value).strip()


def _cell_raw(row: tuple, idx: int | None):
    if idx is None or idx >= len(row):
        return None
    return row[idx]


async def import_scores_from_excel(
    content: bytes,
    class_id: uuid.UUID | None,
    subject_id: uuid.UUID | None,
    semester_id: uuid.UUID | None,
    exam_type: str | None,
    exam_date: date | None,
    teacher_id: uuid.UUID,
    db: AsyncSession,
) -> dict:
    """解析 Excel 并批量导入成绩。

    每行可自带 班级/学科/学期/考试类型/考试日期，未填写时使用传入的默认值。
    同一学生、学科、学期、考试类型、考试日期已存在成绩则更新。
    """
    base_exam_type = (exam_type or "").strip() or None

    subjects = list((await db.execute(select(Subject))).scalars().all())
    semesters = list((await db.execute(select(Semester))).scalars().all())
    class_rows = (await db.execute(
        select(Class, School.name).join(School, Class.school_id == School.id)
    )).all()

    subject_lookup = _build_subject_lookup(subjects)
    semester_lookup = _build_semester_lookup(semesters)
    class_lookup = _build_class_lookup(class_rows)

    if class_id is not None and class_id not in {c.id for c, _ in class_rows}:
        raise HTTPException(status_code=404, detail="班级不存在")
    if subject_id is not None and subject_id not in {s.id for s in subjects}:
        raise HTTPException(status_code=404, detail="学科不存在")
    if semester_id is not None and semester_id not in {s.id for s in semesters}:
        raise HTTPException(status_code=404, detail="学期不存在")

    try:
        wb = load_workbook(BytesIO(content), data_only=True, read_only=True)
    except Exception:
        raise HTTPException(status_code=400, detail="无法解析 Excel 文件，请使用模板填写后上传")
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        raise HTTPException(status_code=400, detail="Excel 文件为空")

    header_idx = None
    col_map: dict[str, int] = {}
    for idx, row in enumerate(rows):
        if not row or all(v is None or str(v).strip() == "" for v in row):
            continue
        header_idx = idx
        for ci, v in enumerate(row):
            key = str(v).strip() if v is not None else ""
            for field, aliases in IMPORT_HEADERS.items():
                if key in aliases:
                    col_map[field] = ci
        break
    if header_idx is None or "username" not in col_map or "score" not in col_map:
        raise HTTPException(status_code=400, detail="Excel 表头缺少必填列：用户名、成绩，请下载模板填写")

    raw_rows = []
    for row_no, row in enumerate(rows[header_idx + 1:], start=header_idx + 2):
        if not row or all(v is None or str(v).strip() == "" for v in row):
            continue
        raw_rows.append((row_no, row))
    if not raw_rows:
        raise HTTPException(status_code=400, detail="Excel 中没有可导入的数据行")

    # 解析用户名 -> 用户信息（直接查询用户表）
    usernames = sorted({
        _cell_str(row, col_map.get("username"))
        for _, row in raw_rows if _cell_str(row, col_map.get("username"))
    })
    user_map: dict[str, dict] = {}
    if usernames:
        users_result = await db.execute(select(User).where(User.username.in_(usernames)))
        for u in users_result.scalars().all():
            user_map[u.username] = {
                "id": str(u.id),
                "username": u.username,
                "real_name": u.real_name,
            }

    # 查询这些学生所在的全部班级，校验每行学生是否属于对应班级
    member_pairs: set[tuple[str, str]] = set()
    if user_map:
        member_result = await db.execute(
            select(student_classes.c.student_id, student_classes.c.class_id)
            .where(student_classes.c.student_id.in_([uuid.UUID(u["id"]) for u in user_map.values()]))
        )
        member_pairs = {(str(sid), str(cid)) for sid, cid in member_result.all()}

    errors: list[dict] = []
    parsed: list[tuple] = []
    seen: dict[tuple, int] = {}
    for row_no, row in raw_rows:
        username = _cell_str(row, col_map.get("username"))
        if not username:
            errors.append({"row": row_no, "message": "缺少用户名"})
            continue
        u = user_map.get(username)
        if not u:
            errors.append({"row": row_no, "message": f"用户不存在：{username}"})
            continue
        sid = uuid.UUID(u["id"])

        # 班级
        row_class_id = class_id
        class_text = _cell_str(row, col_map.get("class"))
        if class_text:
            ids = class_lookup.get(_norm_text(class_text), [])
            if not ids:
                errors.append({"row": row_no, "message": f"班级不存在：{class_text}"})
                continue
            if len(ids) > 1:
                if class_id in ids:
                    row_class_id = class_id
                else:
                    errors.append({"row": row_no, "message": f"班级名称不唯一，请填写完整名称：{class_text}"})
                    continue
            else:
                row_class_id = ids[0]
        if row_class_id is None:
            errors.append({"row": row_no, "message": "缺少班级：请在 Excel 中填写「班级」或先在页面选择班级"})
            continue
        if (u["id"], str(row_class_id)) not in member_pairs:
            name = u.get("real_name") or username
            errors.append({"row": row_no, "message": f"{name} 不在所选班级中"})
            continue

        # 学科
        row_subject_id = subject_id
        subject_text = _cell_str(row, col_map.get("subject"))
        if subject_text:
            ids = subject_lookup.get(_norm_text(subject_text), [])
            if not ids:
                errors.append({"row": row_no, "message": f"学科不存在：{subject_text}"})
                continue
            if len(ids) > 1:
                errors.append({"row": row_no, "message": f"学科名称不唯一：{subject_text}"})
                continue
            row_subject_id = ids[0]
        if row_subject_id is None:
            errors.append({"row": row_no, "message": "缺少学科：请在 Excel 中填写「学科」或先在页面选择学科"})
            continue

        # 学期
        row_semester_id = semester_id
        semester_text = _cell_str(row, col_map.get("semester"))
        if semester_text:
            ids = semester_lookup.get(_norm_text(semester_text), [])
            if not ids:
                errors.append({"row": row_no, "message": f"学期不存在或格式不正确：{semester_text}（示例：三年级上学期）"})
                continue
            if len(ids) > 1:
                errors.append({"row": row_no, "message": f"学期不唯一：{semester_text}"})
                continue
            row_semester_id = ids[0]
        if row_semester_id is None:
            errors.append({"row": row_no, "message": "缺少学期：请在 Excel 中填写「学期」或先在页面选择学期"})
            continue

        # 考试类型
        row_exam_type = _cell_str(row, col_map.get("exam_type")) or base_exam_type
        if row_exam_type and len(row_exam_type) > 20:
            errors.append({"row": row_no, "message": f"考试类型不能超过 20 个字符：{row_exam_type}"})
            continue

        # 考试日期
        date_raw = _cell_raw(row, col_map.get("exam_date"))
        if date_raw is None or (isinstance(date_raw, str) and date_raw.strip() == ""):
            row_exam_date = exam_date
        else:
            try:
                row_exam_date = _parse_exam_date(date_raw)
            except ValueError as e:
                errors.append({"row": row_no, "message": str(e)})
                continue

        # 成绩
        score_raw = _cell_raw(row, col_map.get("score"))
        if score_raw is None or isinstance(score_raw, bool) or str(score_raw).strip() == "":
            errors.append({"row": row_no, "message": "成绩不能为空"})
            continue
        try:
            score = Decimal(str(score_raw).strip()).quantize(Decimal("0.1"))
        except (InvalidOperation, ValueError):
            errors.append({"row": row_no, "message": f"成绩格式不正确：{score_raw}"})
            continue
        if score < 0 or score > 999:
            errors.append({"row": row_no, "message": f"成绩超出范围（0-999）：{score}"})
            continue

        key = (sid, row_subject_id, row_semester_id, row_exam_type, row_exam_date)
        if key in seen:
            errors.append({
                "row": row_no,
                "message": f"与第 {seen[key]} 行重复（同一学生、学科、学期、考试类型、考试日期）",
            })
            continue
        seen[key] = row_no

        note = _cell_str(row, col_map.get("note"))
        parsed.append((
            row_no, sid, row_class_id, row_subject_id, row_semester_id,
            row_exam_type, row_exam_date, score, note or None,
        ))

    existing_map: dict[tuple, Score] = {}
    if parsed:
        result = await db.execute(
            select(Score).where(
                Score.student_id.in_({p[1] for p in parsed}),
                Score.subject_id.in_({p[3] for p in parsed}),
                Score.semester_id.in_({p[4] for p in parsed}),
            )
        )
        for s in result.scalars().all():
            existing_map.setdefault(
                (s.student_id, s.subject_id, s.semester_id, s.exam_type, s.exam_date), s
            )

    created = updated = 0
    affected_groups: set[tuple[uuid.UUID, uuid.UUID, uuid.UUID]] = set()
    for (
        _row_no, sid, row_class_id, row_subject_id, row_semester_id,
        row_exam_type, row_exam_date, score, note,
    ) in parsed:
        key = (sid, row_subject_id, row_semester_id, row_exam_type, row_exam_date)
        existing = existing_map.get(key)
        if existing:
            existing.score = score
            if note is not None:
                existing.note = note
            updated += 1
            affected_groups.add((existing.class_id, existing.subject_id, existing.semester_id))
        else:
            db.add(Score(
                student_id=sid,
                class_id=row_class_id,
                subject_id=row_subject_id,
                semester_id=row_semester_id,
                score=score,
                exam_type=row_exam_type,
                exam_date=row_exam_date,
                note=note,
                teacher_id=teacher_id,
            ))
            created += 1
            affected_groups.add((row_class_id, row_subject_id, row_semester_id))

    if created or updated:
        await db.flush()
        for cid, sub_id, sem_id in affected_groups:
            await _update_class_ranks(cid, sub_id, sem_id, db)
        await db.commit()

    return {
        "total": len(raw_rows),
        "created": created,
        "updated": updated,
        "errors": errors,
    }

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

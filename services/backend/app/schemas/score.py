import uuid
from datetime import datetime, date
from decimal import Decimal
from pydantic import BaseModel, field_validator


class SubjectCreate(BaseModel):
    name: str
    category: str | None = None
    applicable_grades: list[int] | None = None
    description: str | None = None


class SubjectSchema(BaseModel):
    id: uuid.UUID
    name: str
    category: str | None
    applicable_grades: list[int] | None
    description: str | None

    class Config:
        from_attributes = True


class SemesterCreate(BaseModel):
    year: int
    term: str   # 上 / 下
    start_date: datetime | None = None
    end_date: datetime | None = None

    @field_validator("term")
    @classmethod
    def term_valid(cls, v: str) -> str:
        if v not in ("上", "下"):
            raise ValueError("term 只能为 '上' 或 '下'")
        return v


class SemesterSchema(BaseModel):
    id: uuid.UUID
    year: int
    term: str
    start_date: datetime | None
    end_date: datetime | None

    class Config:
        from_attributes = True


class ScoreCreate(BaseModel):
    student_id: uuid.UUID
    class_id: uuid.UUID
    subject_id: uuid.UUID
    semester_id: uuid.UUID
    score: Decimal
    exam_type: str | None = None   # 小测/月考/期中/期末/模拟
    exam_date: date | None = None
    note: str | None = None

    @field_validator("score")
    @classmethod
    def score_range(cls, v: Decimal) -> Decimal:
        if v < 0 or v > 999:
            raise ValueError("分数范围 0-999")
        return v


class ScoreBatchCreate(BaseModel):
    scores: list[ScoreCreate]


class ScoreUpdate(BaseModel):
    score: Decimal | None = None
    exam_type: str | None = None
    exam_date: date | None = None
    note: str | None = None

    @field_validator("score")
    @classmethod
    def score_range(cls, v: Decimal | None) -> Decimal | None:
        if v is not None and (v < 0 or v > 999):
            raise ValueError("分数范围 0-999")
        return v


class ScoreSchema(BaseModel):
    id: uuid.UUID
    student_id: uuid.UUID
    class_id: uuid.UUID
    subject_id: uuid.UUID
    semester_id: uuid.UUID
    score: Decimal
    exam_type: str | None
    exam_date: date | None
    rank_in_class: int | None
    teacher_id: uuid.UUID | None
    note: str | None
    created_at: datetime
    subject: SubjectSchema | None = None
    semester: SemesterSchema | None = None

    class Config:
        from_attributes = True


class PageResult(BaseModel):
    items: list[ScoreSchema]
    total: int
    page: int
    page_size: int

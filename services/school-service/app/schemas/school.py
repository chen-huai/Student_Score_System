import uuid
from datetime import datetime
from pydantic import BaseModel, field_validator


def _empty_to_none(v: str | None) -> str | None:
    return None if v == '' else v


class SchoolCreate(BaseModel):
    name: str
    code: str | None = None
    address: str | None = None
    phone: str | None = None
    logo_url: str | None = None

    @field_validator('code', 'address', 'phone', 'logo_url', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        return _empty_to_none(v)


class SchoolUpdate(BaseModel):
    name: str | None = None
    code: str | None = None
    address: str | None = None
    phone: str | None = None
    logo_url: str | None = None
    is_active: bool | None = None

    @field_validator('code', 'address', 'phone', 'logo_url', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        return _empty_to_none(v)


class SchoolSchema(BaseModel):
    id: uuid.UUID
    name: str
    code: str | None
    address: str | None
    phone: str | None
    logo_url: str | None
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class ClassCreate(BaseModel):
    name: str
    year: int                              # 届次年份，如 2024（2024年9月入学的这届）
    school_type: str = "小学"              # 小学 / 初中 / 高中
    head_teacher_id: uuid.UUID | None = None


class ClassUpdate(BaseModel):
    name: str | None = None
    year: int | None = None
    school_type: str | None = None
    head_teacher_id: uuid.UUID | None = None


class ClassSchema(BaseModel):
    id: uuid.UUID
    school_id: uuid.UUID
    name: str
    year: int
    school_type: str
    head_teacher_id: uuid.UUID | None
    created_at: datetime

    class Config:
        from_attributes = True


class TeacherSchoolBind(BaseModel):
    school_id: uuid.UUID
    is_primary: bool = False


class TeacherClassBind(BaseModel):
    class_id: uuid.UUID


class StudentClassBind(BaseModel):
    student_id: uuid.UUID


class ClassWithSchoolSchema(ClassSchema):
    school_name: str


class PageResult(BaseModel):
    items: list
    total: int
    page: int
    page_size: int

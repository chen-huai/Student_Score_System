import uuid
from datetime import datetime

from sqlalchemy import String, Boolean, DateTime, Text, ForeignKey, Table, Column, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.base import Base

# 教师-学校 多对多关联表
teacher_schools = Table(
    "teacher_schools",
    Base.metadata,
    Column("teacher_id", UUID(as_uuid=True), primary_key=True),  # 对应 auth-service 的 user.id
    Column("school_id", UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), primary_key=True),
    Column("is_primary", Boolean, default=False),                  # 是否主要学校
)

# 学生-班级 多对多关联表（学生可转班，历史记录保留）
student_classes = Table(
    "student_classes",
    Base.metadata,
    Column("student_id", UUID(as_uuid=True), primary_key=True),
    Column("class_id", UUID(as_uuid=True), ForeignKey("classes.id", ondelete="CASCADE"), primary_key=True),
    Column("joined_at", DateTime(timezone=True), server_default=func.now()),
    Column("is_current", Boolean, default=True),                   # 是否当前班级
)

# 教师-班级 多对多关联表（任课/带班教师）
teacher_classes = Table(
    "teacher_classes",
    Base.metadata,
    Column("teacher_id", UUID(as_uuid=True), primary_key=True),
    Column("class_id", UUID(as_uuid=True), ForeignKey("classes.id", ondelete="CASCADE"), primary_key=True),
    Column("role", String(20), default="teacher"),                 # teacher / head_teacher
)


class School(Base):
    __tablename__ = "schools"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    code: Mapped[str | None] = mapped_column(String(50), unique=True, nullable=True)  # 学校编码
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    logo_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    classes: Mapped[list["Class"]] = relationship("Class", back_populates="school", cascade="all, delete-orphan")


class Class(Base):
    __tablename__ = "classes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(50), nullable=False)               # 班级名称，如 "二班"
    year: Mapped[int] = mapped_column(Integer, nullable=False)                  # 届次年份，如 2024（2024年9月入学）
    school_type: Mapped[str] = mapped_column(String(10), nullable=False, default="小学")  # 小学/初中/高中
    head_teacher_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    school: Mapped["School"] = relationship("School", back_populates="classes")

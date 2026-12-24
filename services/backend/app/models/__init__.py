"""统一导入所有模型，确保 Base.metadata 包含全部表"""
from app.models.user import User, Role, Permission, RefreshToken, user_roles, role_permissions
from app.models.school import School, Class, teacher_schools, student_classes, teacher_classes
from app.models.score import Subject, Semester, Score

__all__ = [
    "User", "Role", "Permission", "RefreshToken", "user_roles", "role_permissions",
    "School", "Class", "teacher_schools", "student_classes", "teacher_classes",
    "Subject", "Semester", "Score",
]

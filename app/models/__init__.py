"""
ORM Models 占位（Phase 2）。

Phase 1 不引入数据库依赖；本目录用于未来接入 SQLAlchemy/Alembic 时承载模型定义。
"""
from app.models.exercise import Exercise
from app.models.user import User
from app.models.workout import WorkoutPlan, WorkoutRecord

__all__ = ["Exercise", "User", "WorkoutPlan", "WorkoutRecord"]

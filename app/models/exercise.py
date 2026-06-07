from __future__ import annotations

from sqlalchemy import JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Exercise(Base):
    __tablename__ = "exercises"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    muscle_group: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    equipment: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    difficulty: Mapped[str] = mapped_column(String(32), nullable=False)
    animation_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    tips: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    common_mistakes: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    safety_notes: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)


from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class CompletedWorkoutItem(BaseModel):
    exercise_name: str
    sets: int = Field(ge=1)
    reps: int = Field(ge=1)
    weight_kg: float | None = Field(default=None, ge=0)


class WorkoutCheckinRequest(BaseModel):
    user_id: UUID
    plan_id: UUID | None = None
    completed_items: list[CompletedWorkoutItem] = Field(default_factory=list)
    perceived_effort: int = Field(ge=1, le=10)
    note: str | None = None


class WorkoutCheckinResponse(BaseModel):
    ok: bool
    feedback: str
    saved_count: int | None = None


class WorkoutCheckinRecord(BaseModel):
    user_id: UUID
    plan_id: UUID | None = None
    completed_items: list[dict[str, Any]]
    perceived_effort: int
    note: str | None = None


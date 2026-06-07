from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, Field


class MuscleGroupEntry(BaseModel):
    group: str
    count: int
    label: str | None = None


class WeeklyStats(BaseModel):
    total_workouts: int
    total_exercises: int
    total_duration_min: int
    average_effort: float | None = None
    active_days: int
    muscle_group_distribution: list[MuscleGroupEntry] = Field(default_factory=list)
    preferred_equipment: list[str] = Field(default_factory=list)


class StreakInfo(BaseModel):
    current_streak: int
    longest_streak: int
    last_training_date: str | None = None


class TrainingStatsResponse(BaseModel):
    user_id: UUID
    weekly: WeeklyStats
    streak: StreakInfo
    total_records_all_time: int
    recent_high_effort_count: int

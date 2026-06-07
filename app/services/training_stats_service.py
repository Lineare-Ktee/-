from __future__ import annotations

from datetime import date, timedelta
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.data.rhythm_mappings import GROUP_LABELS
from app.models.workout import WorkoutRecord
from app.schemas.stats import (
    MuscleGroupEntry,
    StreakInfo,
    TrainingStatsResponse,
    WeeklyStats,
)


class TrainingStatsService:
    def __init__(self, db: Session):
        self.db = db

    def get_stats(self, user_id: UUID) -> TrainingStatsResponse:
        today = date.today()
        week_ago = today - timedelta(days=6)

        # ── 近 7 天记录 ──
        rows = self.db.execute(
            select(
                WorkoutRecord.muscle_group,
                WorkoutRecord.date,
                WorkoutRecord.perceived_effort,
                WorkoutRecord.sets,
                WorkoutRecord.duration_min,
                WorkoutRecord.exercise_name,
            )
            .where(WorkoutRecord.user_id == user_id)
            .where(WorkoutRecord.completed.is_(True))
            .where(WorkoutRecord.date >= week_ago)
            .order_by(WorkoutRecord.date.desc())
        ).all()

        # 近 7 天统计
        total_exercises = len(rows)
        active_dates: set[date] = set()
        effort_scores: list[int] = []
        muscle_counts: dict[str, int] = {}
        equipment_set: set[str] = set()
        total_duration = 0

        for row in rows:
            active_dates.add(row.date)
            if row.perceived_effort:
                effort_scores.append(row.perceived_effort)
            if row.muscle_group and row.muscle_group != "unknown":
                muscle_counts[row.muscle_group] = muscle_counts.get(row.muscle_group, 0) + 1
            if row.muscle_group:
                # 通过 exercise_name 反查 equipment 的逻辑不在 record 上
                pass

        # 从 Exercise 表反查 equipment
        if rows:
            from app.models.exercise import Exercise

            exercise_names = list({r.exercise_name for r in rows if r.exercise_name})
            if exercise_names:
                eq_rows = self.db.execute(
                    select(Exercise.equipment).where(Exercise.name.in_(exercise_names)).distinct()
                ).all()
                for eq_row in eq_rows:
                    equipment_set.add(str(eq_row[0]))

        avg_effort = round(sum(effort_scores) / len(effort_scores), 1) if effort_scores else None

        muscle_distribution = [
            MuscleGroupEntry(group=group, count=count, label=GROUP_LABELS.get(group))
            for group, count in sorted(muscle_counts.items(), key=lambda x: -x[1])
        ]

        # ── 所有时间训练记录数 ──
        total_all_time = self.db.scalar(
            select(func.count(WorkoutRecord.id)).where(
                WorkoutRecord.user_id == user_id,
                WorkoutRecord.completed.is_(True),
            )
        ) or 0

        # ── 连续天数计算 ──
        all_dates = self.db.execute(
            select(WorkoutRecord.date)
            .where(WorkoutRecord.user_id == user_id, WorkoutRecord.completed.is_(True))
            .distinct()
            .order_by(WorkoutRecord.date.desc())
        ).scalars().all()

        current_streak = 0
        longest_streak = 0
        temp_streak = 0
        last_date: date | None = None

        for d in sorted(set(all_dates), reverse=True):
            if last_date is None:
                current_streak = 1
                last_date = d
                temp_streak = 1
            elif (last_date - d).days == 1:
                current_streak += 1
                last_date = d
                temp_streak += 1
            else:
                # 打破连续
                longest_streak = max(longest_streak, temp_streak)
                temp_streak = 1
                last_date = d

        longest_streak = max(longest_streak, temp_streak)

        # 检查当前连续是否已断
        if all_dates:
            most_recent = all_dates[0]
            if (today - most_recent).days > 1:
                current_streak = 0
        else:
            current_streak = 0

        last_date_str = str(all_dates[0]) if all_dates else None

        # ── 高强度次数 ──
        high_effort_count = sum(1 for s in effort_scores if s >= 8)

        return TrainingStatsResponse(
            user_id=user_id,
            weekly=WeeklyStats(
                total_workouts=len(active_dates),
                total_exercises=total_exercises,
                total_duration_min=total_duration,
                average_effort=avg_effort,
                active_days=len(active_dates),
                muscle_group_distribution=muscle_distribution,
                preferred_equipment=sorted(equipment_set),
            ),
            streak=StreakInfo(
                current_streak=current_streak,
                longest_streak=longest_streak,
                last_training_date=last_date_str,
            ),
            total_records_all_time=int(total_all_time),
            recent_high_effort_count=high_effort_count,
        )

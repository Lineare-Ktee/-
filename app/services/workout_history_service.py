from datetime import date, timedelta
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.workout import WorkoutRecord


class WorkoutHistoryService:
    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def _calculate_continuous_training_days(training_dates: list[date]) -> int:
        if not training_dates:
            return 0

        streak = 1
        for current_date, previous_date in zip(training_dates, training_dates[1:]):
            if (current_date - previous_date).days == 1:
                streak += 1
                continue
            break
        return streak

    def get_recent_summary(self, user_id: UUID, days: int = 7) -> dict:
        start_date = date.today() - timedelta(days=days - 1)

        rows = self.db.execute(
            select(
                WorkoutRecord.muscle_group,
                func.count(WorkoutRecord.id),
            )
            .where(WorkoutRecord.user_id == user_id)
            .where(WorkoutRecord.completed.is_(True))
            .where(WorkoutRecord.date >= start_date)
            .group_by(WorkoutRecord.muscle_group)
        ).all()

        muscle_group_counts = {
            muscle_group: int(count)
            for muscle_group, count in rows
            if muscle_group and muscle_group != "unknown"
        }

        records = self.db.execute(
            select(
                WorkoutRecord.date,
                WorkoutRecord.muscle_group,
                WorkoutRecord.perceived_effort,
            )
            .where(WorkoutRecord.user_id == user_id)
            .where(WorkoutRecord.completed.is_(True))
            .where(WorkoutRecord.date >= start_date)
            .order_by(WorkoutRecord.date.desc())
        ).all()

        last_group_rows = self.db.execute(
            select(
                WorkoutRecord.muscle_group,
                func.max(WorkoutRecord.date),
            )
            .where(WorkoutRecord.user_id == user_id)
            .where(WorkoutRecord.completed.is_(True))
            .group_by(WorkoutRecord.muscle_group)
        ).all()

        group_last_training_date = {
            muscle_group: last_date.isoformat()
            for muscle_group, last_date in last_group_rows
            if muscle_group and muscle_group != "unknown" and last_date is not None
        }
        group_days_since_last_training = {
            muscle_group: (date.today() - last_date).days
            for muscle_group, last_date in (
                (group, date.fromisoformat(last_date_str))
                for group, last_date_str in group_last_training_date.items()
            )
        }

        unique_dates = sorted({record.date for record in records}, reverse=True)
        total_completed_records = len(records)
        recent_high_effort_count = sum(
            1 for _, _, perceived_effort in records if (perceived_effort or 0) >= 8
        )
        dominant_muscle_groups = [
            group
            for group, count in sorted(
                muscle_group_counts.items(),
                key=lambda item: (-item[1], item[0]),
            )
            if count > 0
        ]

        return {
            "muscle_group_counts": muscle_group_counts,
            "group_last_training_date": group_last_training_date,
            "group_days_since_last_training": group_days_since_last_training,
            "total_completed_records": total_completed_records,
            "continuous_training_days": self._calculate_continuous_training_days(unique_dates),
            "last_training_date": unique_dates[0].isoformat() if unique_dates else None,
            "recent_high_effort_count": recent_high_effort_count,
            "dominant_muscle_groups": dominant_muscle_groups,
        }

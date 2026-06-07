from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.seed import seed_exercises
from app.models.exercise import Exercise
from app.models.user import User
from app.models.workout import WorkoutPlan, WorkoutRecord
from app.schemas.workout import WorkoutCheckinRequest, WorkoutCheckinResponse


class WorkoutService:
    def __init__(self, db: Session):
        self.db = db

    def _ensure_user_exists(self, user_id: UUID) -> None:
        existing_user = self.db.get(User, user_id)
        if existing_user is not None:
            return

        self.db.add(
            User(
                id=user_id,
                nickname=f"user-{str(user_id)[:8]}",
                goal="general_fitness",
                experience_level="beginner",
            )
        )
        self.db.flush()

    def _resolve_plan_id(self, plan_id: UUID | None) -> UUID | None:
        if plan_id is None:
            return None

        existing_plan = self.db.get(WorkoutPlan, plan_id)
        if existing_plan is None:
            return None
        return existing_plan.id

    def _resolve_muscle_group(self, exercise_name: str) -> str:
        seed_exercises(self.db)
        exercise = self.db.scalar(select(Exercise).where(Exercise.name == exercise_name))
        if exercise is None:
            return "unknown"
        return exercise.muscle_group

    def checkin(self, request: WorkoutCheckinRequest) -> WorkoutCheckinResponse:
        self._ensure_user_exists(request.user_id)

        resolved_plan_id = self._resolve_plan_id(request.plan_id)
        for item in request.completed_items:
            record = WorkoutRecord(
                user_id=request.user_id,
                plan_id=resolved_plan_id,
                exercise_name=item.exercise_name,
                muscle_group=self._resolve_muscle_group(item.exercise_name),
                sets=item.sets,
                reps=item.reps,
                weight_kg=item.weight_kg,
                perceived_effort=request.perceived_effort,
                completed=True,
            )
            self.db.add(record)

        self.db.commit()
        count = self.db.scalar(
            select(func.count(WorkoutRecord.id)).where(WorkoutRecord.user_id == request.user_id)
        )
        count = int(count or 0)

        if count >= 3:
            feedback = f"今天完成得不错。你已经连续训练 {count} 次，习惯正在形成。"
        else:
            feedback = "今天完成得不错。稳定记录训练，就是在为长期进步打基础。"

        return WorkoutCheckinResponse(ok=True, feedback=feedback, saved_count=count)

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.seed import seed_exercises
from app.models.exercise import Exercise
from app.schemas.exercise import ExerciseOutput


class ExerciseService:
    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def _to_output(exercise: Exercise) -> ExerciseOutput:
        return ExerciseOutput(
            name=exercise.name,
            muscle_group=exercise.muscle_group,
            equipment=exercise.equipment,
            difficulty=exercise.difficulty,
            animation_url=exercise.animation_url,
            tips=exercise.tips,
            common_mistakes=exercise.common_mistakes,
            safety_notes=exercise.safety_notes,
        )

    def list_exercises(
        self,
        muscle_group: str | None = None,
        equipment: str | None = None,
    ) -> list[ExerciseOutput]:
        seed_exercises(self.db)

        stmt = select(Exercise).order_by(Exercise.id.asc())
        if muscle_group:
            stmt = stmt.where(Exercise.muscle_group == muscle_group)
        if equipment:
            stmt = stmt.where(Exercise.equipment == equipment)

        exercises = self.db.scalars(stmt).all()
        return [self._to_output(exercise) for exercise in exercises]

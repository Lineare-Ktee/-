from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.data.exercise_catalog import EXERCISE_CATALOG
from app.models.exercise import Exercise


def seed_exercises(session: Session) -> None:
    existing_count = session.scalar(select(func.count(Exercise.id)))
    if existing_count and existing_count > 0:
        return

    session.add_all([Exercise(**exercise) for exercise in EXERCISE_CATALOG])
    session.commit()

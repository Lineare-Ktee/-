from pathlib import Path

from sqlalchemy import inspect

from app.db.session import configure_database, create_all_tables, get_db_session
from app.models.base import Base
from app.models.exercise import Exercise
from app.models.user import User
from app.models.workout import WorkoutPlan, WorkoutRecord


def test_database_module_can_create_expected_tables(tmp_path) -> None:
    database_path = tmp_path / "gymai.db"
    engine = configure_database(f"sqlite:///{database_path}")

    create_all_tables(engine)
    tables = set(inspect(engine).get_table_names())

    assert {"users", "exercises", "workout_plans", "workout_records"} <= tables
    assert Base.metadata.tables["users"].name == "users"


def test_database_session_can_persist_user(tmp_path) -> None:
    database_path = tmp_path / "gymai.db"
    engine = configure_database(f"sqlite:///{database_path}")
    create_all_tables(engine)

    session_generator = get_db_session()
    session = next(session_generator)
    try:
        user = User(
            nickname="Chris",
            goal="gain_muscle",
            experience_level="beginner",
        )
        session.add(user)
        session.commit()
        session.refresh(user)

        assert user.id is not None
        assert user.nickname == "Chris"
    finally:
        session.close()
        try:
            next(session_generator)
        except StopIteration:
            pass


def test_initial_alembic_migration_file_exists() -> None:
    version_files = list(Path("alembic/versions").glob("*.py"))

    assert version_files


def test_database_models_support_workout_entities(tmp_path) -> None:
    database_path = tmp_path / "gymai.db"
    engine = configure_database(f"sqlite:///{database_path}")
    create_all_tables(engine)

    session_generator = get_db_session()
    session = next(session_generator)
    try:
        user = User(
            nickname="Alex",
            goal="fat_loss",
            experience_level="intermediate",
        )
        session.add(user)
        session.flush()

        plan = WorkoutPlan(
            user_id=user.id,
            title="今日宜：哑铃上肢力量训练",
            plan_type="strength",
            intensity="medium",
            duration_min=45,
            source="rule_engine",
            plan_json={"items": []},
            rhythm_json={"yi": ["稳定推进"]},
            safety_notes=["注意热身"],
        )
        session.add(plan)
        session.flush()

        record = WorkoutRecord(
            user_id=user.id,
            plan_id=plan.id,
            exercise_name="哑铃卧推",
            muscle_group="chest",
            sets=4,
            reps=10,
            weight_kg=20,
            perceived_effort=7,
            completed=True,
        )
        session.add(record)
        session.commit()

        saved_record = session.get(WorkoutRecord, record.id)
        assert saved_record is not None
        assert saved_record.exercise_name == "哑铃卧推"
    finally:
        session.close()
        try:
            next(session_generator)
        except StopIteration:
            pass

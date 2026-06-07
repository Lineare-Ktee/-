from datetime import date, timedelta
from uuid import UUID

from app.db.session import configure_database, create_all_tables, get_db_session
from app.models.user import User
from app.models.workout import WorkoutRecord
from app.services.workout_history_service import WorkoutHistoryService


def build_session(tmp_path):
    database_path = tmp_path / "history-service.db"
    engine = configure_database(f"sqlite:///{database_path}")
    create_all_tables(engine)
    session_generator = get_db_session()
    session = next(session_generator)
    return session, session_generator


def close_session(session, session_generator) -> None:
    session.close()
    try:
        next(session_generator)
    except StopIteration:
        pass


def test_workout_history_service_counts_recent_muscle_groups(tmp_path) -> None:
    session, session_generator = build_session(tmp_path)
    user = User(
        id=UUID("11111111-1111-1111-1111-111111111111"),
        nickname="Chris",
        goal="gain_muscle",
        experience_level="beginner",
    )
    session.add(user)
    session.commit()

    session.add_all(
        [
            WorkoutRecord(
                user_id=user.id,
                date=date.today() - timedelta(days=1),
                exercise_name="哑铃卧推",
                muscle_group="chest",
                completed=True,
            ),
            WorkoutRecord(
                user_id=user.id,
                date=date.today() - timedelta(days=2),
                exercise_name="哑铃划船",
                muscle_group="back",
                completed=True,
            ),
            WorkoutRecord(
                user_id=user.id,
                date=date.today() - timedelta(days=20),
                exercise_name="徒手深蹲",
                muscle_group="legs",
                completed=True,
            ),
        ]
    )
    session.commit()

    try:
        summary = WorkoutHistoryService(db=session).get_recent_summary(user.id)

        assert summary["total_completed_records"] == 2
        assert summary["muscle_group_counts"]["chest"] == 1
        assert summary["muscle_group_counts"]["back"] == 1
        assert "legs" not in summary["muscle_group_counts"]
        assert summary["group_last_training_date"]["chest"] == (date.today() - timedelta(days=1)).isoformat()
        assert summary["group_days_since_last_training"]["back"] == 2
    finally:
        close_session(session, session_generator)


def test_workout_history_service_tracks_continuous_days_and_high_effort(tmp_path) -> None:
    session, session_generator = build_session(tmp_path)
    user = User(
        id=UUID("22222222-2222-2222-2222-222222222222"),
        nickname="Jamie",
        goal="general_fitness",
        experience_level="intermediate",
    )
    session.add(user)
    session.commit()

    session.add_all(
        [
            WorkoutRecord(
                user_id=user.id,
                date=date.today(),
                exercise_name="哑铃卧推",
                muscle_group="chest",
                perceived_effort=8,
                completed=True,
            ),
            WorkoutRecord(
                user_id=user.id,
                date=date.today() - timedelta(days=1),
                exercise_name="高脚杯深蹲",
                muscle_group="legs",
                perceived_effort=9,
                completed=True,
            ),
            WorkoutRecord(
                user_id=user.id,
                date=date.today() - timedelta(days=2),
                exercise_name="哑铃划船",
                muscle_group="back",
                perceived_effort=6,
                completed=True,
            ),
        ]
    )
    session.commit()

    try:
        summary = WorkoutHistoryService(db=session).get_recent_summary(user.id)

        assert summary["continuous_training_days"] == 3
        assert summary["recent_high_effort_count"] == 2
        assert summary["last_training_date"] == date.today().isoformat()
        assert summary["dominant_muscle_groups"] == ["back", "chest", "legs"]
    finally:
        close_session(session, session_generator)

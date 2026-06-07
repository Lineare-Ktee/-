from uuid import UUID

from app.db.session import configure_database, create_all_tables, get_db_session
from app.models.user import User
from app.models.workout import WorkoutRecord
from app.schemas.workout import CompletedWorkoutItem, WorkoutCheckinRequest
from app.services.workout_service import WorkoutService


def build_request(user_id: str, plan_id: str | None = "22222222-2222-2222-2222-222222222222") -> WorkoutCheckinRequest:
    return WorkoutCheckinRequest(
        user_id=user_id,
        plan_id=plan_id,
        completed_items=[
            CompletedWorkoutItem(
                exercise_name="哑铃卧推",
                sets=4,
                reps=10,
                weight_kg=20,
            )
        ],
        perceived_effort=7,
        note="感觉还可以",
    )


def build_session(tmp_path):
    database_path = tmp_path / "workout-service.db"
    engine = configure_database(f"sqlite:///{database_path}")
    create_all_tables(engine)
    session_generator = get_db_session()
    session = next(session_generator)
    return session, session_generator


def create_user(session, nickname: str, user_id: str | None = None) -> User:
    user = User(
        id=UUID(user_id) if user_id else None,
        nickname=nickname,
        goal="gain_muscle",
        experience_level="beginner",
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


def close_session(session, session_generator) -> None:
    session.close()
    try:
        next(session_generator)
    except StopIteration:
        pass


def test_workout_service_saves_checkin_record(tmp_path) -> None:
    session, session_generator = build_session(tmp_path)
    user = create_user(session, nickname="Chris", user_id="11111111-1111-1111-1111-111111111111")
    service = WorkoutService(db=session)

    try:
        response = service.checkin(build_request(str(user.id)))

        saved_record = session.query(WorkoutRecord).filter_by(user_id=user.id).one()

        assert response.ok is True
        assert response.saved_count == 1
        assert saved_record.exercise_name == "哑铃卧推"
        assert saved_record.muscle_group == "chest"
        assert saved_record.completed is True
    finally:
        close_session(session, session_generator)


def test_workout_service_returns_positive_feedback(tmp_path) -> None:
    session, session_generator = build_session(tmp_path)
    user = create_user(session, nickname="Chris", user_id="11111111-1111-1111-1111-111111111111")
    service = WorkoutService(db=session)

    try:
        response = service.checkin(build_request(str(user.id)))

        assert "不错" in response.feedback
    finally:
        close_session(session, session_generator)


def test_workout_service_counts_same_user_checkins(tmp_path) -> None:
    session, session_generator = build_session(tmp_path)
    user = create_user(session, nickname="Chris", user_id="11111111-1111-1111-1111-111111111111")
    service = WorkoutService(db=session)

    try:
        service.checkin(build_request(str(user.id), plan_id=None))
        service.checkin(build_request(str(user.id), plan_id=None))
        response = service.checkin(build_request(str(user.id), plan_id=None))

        saved_count = session.query(WorkoutRecord).filter_by(user_id=user.id).count()

        assert response.saved_count == 3
        assert saved_count == 3
        assert "连续训练 3 次" in response.feedback
    finally:
        close_session(session, session_generator)

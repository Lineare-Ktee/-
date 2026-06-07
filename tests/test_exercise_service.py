from app.db.session import configure_database, create_all_tables, get_db_session
from app.services.exercise_service import ExerciseService


def build_session(tmp_path):
    database_path = tmp_path / "exercise-service.db"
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


def test_exercise_service_seeds_and_returns_all_exercises(tmp_path) -> None:
    session, session_generator = build_session(tmp_path)
    service = ExerciseService(db=session)

    try:
        exercises = service.list_exercises()

        assert len(exercises) == 20
    finally:
        close_session(session, session_generator)


def test_exercise_service_filters_by_muscle_group(tmp_path) -> None:
    session, session_generator = build_session(tmp_path)
    service = ExerciseService(db=session)

    try:
        exercises = service.list_exercises(muscle_group="chest")

        assert exercises
        assert all(item.muscle_group == "chest" for item in exercises)
    finally:
        close_session(session, session_generator)


def test_exercise_service_filters_by_equipment(tmp_path) -> None:
    session, session_generator = build_session(tmp_path)
    service = ExerciseService(db=session)

    try:
        exercises = service.list_exercises(equipment="bodyweight")

        assert exercises
        assert all(item.equipment == "bodyweight" for item in exercises)
    finally:
        close_session(session, session_generator)


def test_exercise_service_combines_filters(tmp_path) -> None:
    session, session_generator = build_session(tmp_path)
    service = ExerciseService(db=session)

    try:
        exercises = service.list_exercises(muscle_group="chest", equipment="dumbbell")

        assert exercises
        assert all(item.muscle_group == "chest" for item in exercises)
        assert all(item.equipment == "dumbbell" for item in exercises)
    finally:
        close_session(session, session_generator)


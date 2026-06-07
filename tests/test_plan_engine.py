from datetime import date, timedelta

from app.engines.plan_engine import PlanEngine
from app.schemas.exercise import ExerciseOutput


class StubExerciseService:
    def list_exercises(self, muscle_group=None, equipment=None):
        exercises = [
            ExerciseOutput(
                name="哑铃卧推",
                muscle_group="chest",
                equipment="dumbbell",
                difficulty="beginner",
                animation_url="/assets/animations/dumbbell_press.mp4",
                tips=["肩胛收紧"],
                common_mistakes=[],
                safety_notes=[],
            ),
            ExerciseOutput(
                name="哑铃划船",
                muscle_group="back",
                equipment="dumbbell",
                difficulty="beginner",
                animation_url="/assets/animations/dumbbell_row.mp4",
                tips=["保持背部稳定"],
                common_mistakes=[],
                safety_notes=[],
            ),
            ExerciseOutput(
                name="俯卧撑",
                muscle_group="chest",
                equipment="bodyweight",
                difficulty="beginner",
                animation_url="/assets/animations/pushup.mp4",
                tips=["核心收紧"],
                common_mistakes=[],
                safety_notes=[],
            ),
            ExerciseOutput(
                name="徒手深蹲",
                muscle_group="legs",
                equipment="bodyweight",
                difficulty="beginner",
                animation_url="/assets/animations/bodyweight_squat.mp4",
                tips=["脚掌踩稳"],
                common_mistakes=[],
                safety_notes=[],
            ),
            ExerciseOutput(
                name="哑铃弯举",
                muscle_group="arms",
                equipment="dumbbell",
                difficulty="beginner",
                animation_url="/assets/animations/dumbbell_curl.mp4",
                tips=["上臂固定"],
                common_mistakes=[],
                safety_notes=[],
            ),
            ExerciseOutput(
                name="平板支撑",
                muscle_group="core",
                equipment="bodyweight",
                difficulty="beginner",
                animation_url="/assets/animations/plank.mp4",
                tips=["臀部不过高"],
                common_mistakes=[],
                safety_notes=[],
            ),
        ]
        if muscle_group:
            exercises = [item for item in exercises if item.muscle_group == muscle_group]
        if equipment:
            exercises = [item for item in exercises if item.equipment == equipment]
        return exercises


def test_plan_engine_returns_dumbbell_plan_when_dumbbell_available() -> None:
    engine = PlanEngine(exercise_service=StubExerciseService())

    workout = engine.generate(
        recovery={"score": 70, "level": "normal"},
        weather={"extreme_weather": False},
        equipment_override=["dumbbell"],
        available_minutes=45,
        history_summary={
            "muscle_group_counts": {
                "chest": 1,
                "back": 1,
                "legs": 1,
                "shoulders": 0,
                "arms": 0,
                "core": 1,
            },
            "group_last_training_date": {
                "chest": (date.today() - timedelta(days=1)).isoformat(),
                "back": (date.today() - timedelta(days=1)).isoformat(),
                "legs": (date.today() - timedelta(days=1)).isoformat(),
                "shoulders": (date.today() - timedelta(days=1)).isoformat(),
                "core": (date.today() - timedelta(days=1)).isoformat(),
            },
        },
    )

    assert workout.title == "今日宜：臂线流转 · 健身 · 哑铃顺势"
    assert workout.target_group == "arms"
    assert all(item.animation_url for item in workout.items)


def test_plan_engine_returns_bodyweight_plan_when_no_dumbbell_available() -> None:
    engine = PlanEngine(exercise_service=StubExerciseService())

    workout = engine.generate(
        recovery={"score": 70, "level": "normal"},
        weather={"extreme_weather": False},
        equipment_override=["bodyweight"],
        available_minutes=30,
        history_summary={
            "muscle_group_counts": {
                "chest": 1,
                "back": 1,
                "legs": 1,
                "shoulders": 0,
                "arms": 0,
                "core": 1,
            },
            "group_last_training_date": {
                "chest": (date.today() - timedelta(days=1)).isoformat(),
                "back": (date.today() - timedelta(days=1)).isoformat(),
                "legs": (date.today() - timedelta(days=1)).isoformat(),
                "shoulders": (date.today() - timedelta(days=1)).isoformat(),
                "core": (date.today() - timedelta(days=1)).isoformat(),
            },
        },
    )

    assert workout.title == "今日宜：臂线流转 · 健身 · 徒手守势"
    assert workout.target_group == "arms"
    assert all(item.rest_seconds == 60 for item in workout.items)


def test_plan_engine_sets_low_intensity_for_low_recovery() -> None:
    engine = PlanEngine(exercise_service=StubExerciseService())

    workout = engine.generate(
        recovery={"score": 40, "level": "poor"},
        weather={"extreme_weather": False},
        equipment_override=["bodyweight"],
        available_minutes=30,
    )

    assert workout.intensity == "low"


def test_plan_engine_sets_high_intensity_for_high_recovery() -> None:
    engine = PlanEngine(exercise_service=StubExerciseService())

    workout = engine.generate(
        recovery={"score": 85, "level": "good"},
        weather={"extreme_weather": False},
        equipment_override=["dumbbell"],
        available_minutes=60,
    )

    assert workout.intensity == "high"


def test_plan_engine_respects_available_minutes() -> None:
    engine = PlanEngine(exercise_service=StubExerciseService())

    workout = engine.generate(
        recovery={"score": 70, "level": "normal"},
        weather={"extreme_weather": False},
        equipment_override=["dumbbell"],
        available_minutes=55,
    )

    assert workout.duration_min == 55

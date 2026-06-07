import pytest

from app.engines.plan_engine import PlanEngine
from app.engines.recovery_engine import RecoveryEngine
from app.engines.safety_engine import SafetyEngine
from app.schemas.exercise import ExerciseOutput
from app.schemas.multimodal import PhotoAnalysisResult
from app.schemas.plan import TodayPlanRequest
from app.services.encouragement_service import EncouragementService
from app.services.plan_service import PlanService
from app.services.rhythm_service import RhythmService
from app.services.weather_service import WeatherService


class ExtremeWeatherService:
    async def get_weather(self, location) -> dict:
        del location
        return {
            "temperature": 36,
            "condition": "storm",
            "air_quality": "poor",
            "extreme_weather": True,
            "city": None,
            "weather_tag": "storm",
            "outdoor_friendly": False,
            "heat_risk": "medium",
            "humidity_level": "high",
            "rain_risk": "high",
            "air_quality_level": "poor",
        }


class HotWeatherService:
    async def get_weather(self, location) -> dict:
        city = location.city if location else None
        return {
            "temperature": 31,
            "condition": "humid",
            "air_quality": "good",
            "extreme_weather": False,
            "city": city,
            "weather_tag": "humid_heat",
            "outdoor_friendly": True,
            "heat_risk": "medium",
            "humidity_level": "high",
            "rain_risk": "low",
            "air_quality_level": "good",
        }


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
                name="高脚杯深蹲",
                muscle_group="legs",
                equipment="dumbbell",
                difficulty="beginner",
                animation_url="/assets/animations/goblet_squat.mp4",
                tips=["核心收紧"],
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


class StubWorkoutHistoryService:
    def __init__(self, summary=None):
        self.summary = summary or {
            "muscle_group_counts": {},
            "total_completed_records": 0,
        }

    def get_recent_summary(self, user_id):
        del user_id
        return self.summary


class StubMultimodalService:
    def __init__(self, analysis=None):
        self.analysis = analysis or PhotoAnalysisResult(
            equipment=["bodyweight"],
            confidence=0.93,
            environment_summary="室内空地，适合徒手训练。",
            equipment_override=["bodyweight"],
        )

    async def photo_to_plan(self, image_url):
        del image_url
        return self.analysis


class StubMysticCopyService:
    def generate_training_copy(self, context):
        del context
        return type("MysticCopy", (), {"main_copy": "今日水气旺盛。\n水主流动。\n故今日当修背部。", "tone": "水气旺盛"})()

    def generate_rest_copy(self, context):
        del context
        return type("MysticCopy", (), {"main_copy": "今日气机收敛。\n先把恢复放在前面。", "tone": "恢复蓄力"})()


def build_plan_service(
    weather_service,
    history_summary=None,
    multimodal_service=None,
    mystic_copy_service=None,
) -> PlanService:
    return PlanService(
        plan_engine=PlanEngine(exercise_service=StubExerciseService()),
        safety_engine=SafetyEngine(),
        recovery_engine=RecoveryEngine(),
        weather_service=weather_service,
        rhythm_service=RhythmService(),
        encouragement_service=EncouragementService(),
        workout_history_service=StubWorkoutHistoryService(summary=history_summary),
        mystic_copy_service=mystic_copy_service or StubMysticCopyService(),
        multimodal_service=multimodal_service,
    )


@pytest.mark.asyncio
async def test_plan_service_returns_rest_response_when_safety_blocks_training() -> None:
    service = build_plan_service(weather_service=ExtremeWeatherService())

    response = await service.generate_today_plan(
        TodayPlanRequest(
            user_id="11111111-1111-1111-1111-111111111111",
            rhythm_mode=True,
        )
    )

    assert response.decision.should_train is False
    assert response.workout is None
    assert response.rhythm is not None


@pytest.mark.asyncio
async def test_plan_service_returns_training_response_when_safety_allows_training() -> None:
    service = build_plan_service(weather_service=WeatherService())

    response = await service.generate_today_plan(
        TodayPlanRequest(
            user_id="11111111-1111-1111-1111-111111111111",
            equipment_override=["dumbbell"],
            rhythm_mode=True,
        )
    )

    assert response.decision.should_train is True
    assert response.workout is not None
    assert response.rhythm is not None


@pytest.mark.asyncio
async def test_plan_service_skips_rhythm_when_rhythm_mode_is_false() -> None:
    service = build_plan_service(weather_service=WeatherService())

    response = await service.generate_today_plan(
        TodayPlanRequest(
            user_id="11111111-1111-1111-1111-111111111111",
            rhythm_mode=False,
        )
    )

    assert response.decision.should_train is True
    assert response.rhythm is None


@pytest.mark.asyncio
async def test_plan_service_uses_workout_title_as_response_title() -> None:
    service = build_plan_service(weather_service=WeatherService())

    response = await service.generate_today_plan(
        TodayPlanRequest(
            user_id="11111111-1111-1111-1111-111111111111",
            equipment_override=["bodyweight"],
            rhythm_mode=False,
        )
    )

    assert response.workout is not None
    assert response.title == response.workout.title


@pytest.mark.asyncio
async def test_plan_service_includes_mystic_main_copy() -> None:
    service = build_plan_service(weather_service=WeatherService())

    response = await service.generate_today_plan(
        TodayPlanRequest(
            user_id="11111111-1111-1111-1111-111111111111",
            equipment_override=["dumbbell"],
            rhythm_mode=True,
        )
    )

    assert response.main_copy is not None
    assert "故今日" in response.main_copy
    assert response.main_copy_tone is not None


@pytest.mark.asyncio
async def test_plan_service_uses_history_to_avoid_recently_overtrained_group() -> None:
    service = build_plan_service(
        weather_service=WeatherService(),
        history_summary={
            "muscle_group_counts": {
                "chest": 3,
                "back": 2,
                "legs": 0,
                "shoulders": 0,
                "arms": 0,
            },
            "total_completed_records": 5,
        },
    )

    response = await service.generate_today_plan(
        TodayPlanRequest(
            user_id="11111111-1111-1111-1111-111111111111",
            equipment_override=["dumbbell"],
            rhythm_mode=False,
        )
    )

    assert response.workout is not None
    assert response.workout.target_group == "arms"
    assert "臂" in response.workout.title or "哑铃弯举" in {
        item.exercise_name for item in response.workout.items
    }


@pytest.mark.asyncio
async def test_plan_service_surfaces_history_and_weather_signals_in_rhythm() -> None:
    service = build_plan_service(
        weather_service=HotWeatherService(),
        history_summary={
            "muscle_group_counts": {
                "chest": 3,
                "back": 1,
                "legs": 0,
            },
            "total_completed_records": 4,
            "continuous_training_days": 3,
            "recent_high_effort_count": 2,
            "last_training_date": "2026-06-06",
            "dominant_muscle_groups": ["chest"],
        },
    )

    response = await service.generate_today_plan(
        TodayPlanRequest(
            user_id="11111111-1111-1111-1111-111111111111",
            equipment_override=["dumbbell"],
            rhythm_mode=True,
        )
    )

    assert response.rhythm is not None
    assert response.rhythm.theme == "稳中轮换"
    assert "history_rotation" in response.rhythm.source_tags
    assert "weather_heat" in response.rhythm.source_tags
    assert "轮换" in response.rhythm.explanation


@pytest.mark.asyncio
async def test_plan_service_uses_photo_analysis_to_drive_single_group_plan() -> None:
    service = build_plan_service(
        weather_service=WeatherService(),
        multimodal_service=StubMultimodalService(),
    )

    response = await service.generate_today_plan(
        TodayPlanRequest(
            user_id="55555555-5555-5555-5555-555555555555",
            image_url="data:image/png;base64,abc123",
            rhythm_mode=False,
        )
    )

    assert response.environment_source is not None
    assert response.workout is not None
    assert response.workout.target_group == "legs"
    assert response.workout.title.startswith("今日宜：")
    assert all(item.exercise_name in {"徒手深蹲", "高脚杯深蹲"} for item in response.workout.items)

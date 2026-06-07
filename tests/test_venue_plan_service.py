import pytest

from app.engines.plan_engine import PlanEngine
from app.engines.recovery_engine import RecoveryEngine
from app.engines.safety_engine import SafetyEngine
from app.schemas.exercise import ExerciseOutput
from app.schemas.venue import VenueAssessmentResult, VenuePlanOutput
from app.services.encouragement_service import EncouragementService
from app.services.mystic_copy_service import MysticCopyService
from app.services.rhythm_service import RhythmService
from app.services.venue_plan_service import VenuePlanService
from app.services.weather_service import WeatherService


class StubExerciseService:
    def list_exercises(self, muscle_group=None, equipment=None):
        exercises = [
            ExerciseOutput(name="哑铃弯举", muscle_group="arms", equipment="dumbbell", difficulty="beginner",
                           animation_url="/a.mp4", tips=["上臂固定"], common_mistakes=[], safety_notes=[]),
            ExerciseOutput(name="哑铃划船", muscle_group="back", equipment="dumbbell", difficulty="beginner",
                           animation_url="/a.mp4", tips=["背部发力"], common_mistakes=[], safety_notes=[]),
            ExerciseOutput(name="徒手深蹲", muscle_group="legs", equipment="bodyweight", difficulty="beginner",
                           animation_url="/a.mp4", tips=["膝盖对齐"], common_mistakes=[], safety_notes=[]),
            ExerciseOutput(name="平板支撑", muscle_group="core", equipment="bodyweight", difficulty="beginner",
                           animation_url="/a.mp4", tips=["核心收紧"], common_mistakes=[], safety_notes=[]),
        ]
        if muscle_group:
            exercises = [item for item in exercises if item.muscle_group == muscle_group]
        if equipment:
            exercises = [item for item in exercises if item.equipment == equipment]
        return exercises


class StubWorkoutHistoryService:
    def __init__(self, summary=None):
        self.summary = summary or {"muscle_group_counts": {}, "total_completed_records": 0}

    def get_recent_summary(self, user_id):
        del user_id
        return self.summary


class StubMultimodalService:
    async def assess_venue_fengshui(self, image_url=None, user_note=None):
        del image_url, user_note
        return VenuePlanServiceVenueAssessmentFixture()


class VenuePlanServiceVenueAssessmentFixture(VenueAssessmentResult):
    def __init__(self):
        super().__init__(
            equipment=["dumbbell"],
            confidence=0.88,
            environment_summary="哑铃区可用",
            equipment_override=["dumbbell"],
            available_equipment=["dumbbell"],
            occupied_equipment=[],
            uncertain_equipment=[],
            equipment_confidence=0.88,
            venue_note="哑铃区可用",
            fallback_equipment=["bodyweight"],
            venue_recommendation="优先哑铃区",
            scene_tag="clear",
            source_mode="image+note",
        )


def build_service() -> VenuePlanService:
    return VenuePlanService(
        plan_engine=PlanEngine(exercise_service=StubExerciseService()),
        safety_engine=SafetyEngine(),
        recovery_engine=RecoveryEngine(),
        weather_service=WeatherService(),
        rhythm_service=RhythmService(),
        encouragement_service=EncouragementService(),
        workout_history_service=StubWorkoutHistoryService(),
        mystic_copy_service=MysticCopyService(),
        multimodal_service=StubMultimodalService(),
    )


@pytest.mark.asyncio
async def test_venue_plan_service_returns_independent_venue_plan() -> None:
    service = build_service()

    response = await service.generate_venue_plan(
        user_id="11111111-1111-1111-1111-111111111111",
        image_url="data:image/png;base64,abc",
        user_note="哑铃区空闲",
    )

    assert response.assessment is not None
    assert response.plan is not None
    assert response.plan.workout is not None
    assert response.plan.main_copy is not None
    assert response.plan.adjustment_level in {"same", "slight", "different"}

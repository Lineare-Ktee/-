from __future__ import annotations

from typing import Literal

from app.engines.plan_engine import PlanEngine
from app.engines.recovery_engine import RecoveryEngine
from app.engines.safety_engine import SafetyEngine
from app.schemas.multimodal import PhotoAnalysisResult
from app.schemas.plan import ManualStateInput, TodayPlanRequest, TodayPlanResponse
from app.schemas.venue import VenueAssessmentResult, VenueFengshuiResponse, VenuePlanOutput
from app.services.encouragement_service import EncouragementService
from app.services.mystic_copy_service import MysticCopyService
from app.services.multimodal_service import MultimodalService
from app.services.plan_service import PlanService
from app.services.rhythm_context_service import RhythmContextService
from app.services.rhythm_service import RhythmService
from app.services.weather_service import WeatherService
from app.services.user_service import UserService
from app.services.workout_history_service import WorkoutHistoryService


class VenuePlanService:
    def __init__(
        self,
        *,
        plan_engine: PlanEngine,
        safety_engine: SafetyEngine,
        recovery_engine: RecoveryEngine,
        weather_service: WeatherService,
        rhythm_service: RhythmService,
        encouragement_service: EncouragementService,
        workout_history_service: WorkoutHistoryService,
        multimodal_service: MultimodalService,
        user_service: UserService | None = None,
        mystic_copy_service: MysticCopyService | None = None,
        rhythm_context_service: RhythmContextService | None = None,
    ):
        self.multimodal_service = multimodal_service
        self.plan_service = PlanService(
            plan_engine=plan_engine,
            safety_engine=safety_engine,
            recovery_engine=recovery_engine,
            weather_service=weather_service,
            rhythm_service=rhythm_service,
            encouragement_service=encouragement_service,
            workout_history_service=workout_history_service,
            mystic_copy_service=mystic_copy_service,
            rhythm_context_service=rhythm_context_service,
            multimodal_service=multimodal_service,
            user_service=user_service,
            db=None,
        )

    @staticmethod
    def _derive_adjustment_level(assessment: VenueAssessmentResult) -> Literal["same", "slight", "different"]:
        if assessment.scene_tag == "blocked":
            return "different"
        if assessment.occupied_equipment and not assessment.available_equipment:
            return "different"
        if assessment.occupied_equipment or assessment.uncertain_equipment:
            return "slight"
        return "same"

    @staticmethod
    def _venue_title(base_title: str) -> str:
        if base_title.startswith("今日宜："):
            return base_title.replace("今日宜：", "场馆宜练：", 1)
        if base_title.startswith("今日计划"):
            return base_title.replace("今日计划", "场馆宜练", 1)
        return f"场馆宜练：{base_title}"

    @staticmethod
    def _venue_status(assessment: VenueAssessmentResult) -> str:
        return assessment.scene_tag

    @staticmethod
    def _to_photo_analysis(assessment: VenueAssessmentResult) -> PhotoAnalysisResult:
        return PhotoAnalysisResult.model_validate(assessment.model_dump())

    def _build_venue_plan(self, base_plan: TodayPlanResponse, assessment: VenueAssessmentResult) -> VenuePlanOutput:
        adjustment_level = self._derive_adjustment_level(assessment)
        source_tags = list(base_plan.rhythm.source_tags if base_plan.rhythm else [])
        source_tags.extend(
            [
                "venue_mode",
                f"venue_scene_{assessment.scene_tag}",
                f"venue_adjustment_{adjustment_level}",
            ]
        )

        return VenuePlanOutput(
            title=self._venue_title(base_plan.title),
            main_copy=base_plan.main_copy,
            main_copy_tone=base_plan.main_copy_tone,
            decision=base_plan.decision,
            rhythm=base_plan.rhythm,
            workout=base_plan.workout,
            safety_notes=list(base_plan.safety_notes or []),
            encouragement=base_plan.encouragement,
            venue_recommendation=assessment.venue_recommendation,
            venue_status=self._venue_status(assessment),
            adjustment_level=adjustment_level,
            source_tags=source_tags,
            environment_source=assessment.venue_note or assessment.environment_summary,
        )

    async def generate_venue_plan(
        self,
        *,
        user_id,
        image_url: str | None = None,
        user_note: str | None = None,
        rhythm_mode: bool = True,
        manual_state: ManualStateInput | None = None,
    ) -> VenueFengshuiResponse:
        assessment = await self.multimodal_service.assess_venue_fengshui(image_url=image_url, user_note=user_note)
        selected_equipment = assessment.available_equipment or assessment.fallback_equipment or assessment.equipment_override or assessment.equipment or None
        request = TodayPlanRequest(
            user_id=user_id,
            manual_state=manual_state or ManualStateInput(),
            equipment_override=selected_equipment,
            rhythm_mode=rhythm_mode,
            photo_analysis=self._to_photo_analysis(assessment),
        )
        base_plan = await self.plan_service.generate_today_plan(request)
        venue_plan = self._build_venue_plan(base_plan, assessment)
        return VenueFengshuiResponse(assessment=assessment, plan=venue_plan)

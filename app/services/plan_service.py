import logging

from app.engines.safety_engine import SafetyDecision
from app.models.user import User
from app.schemas.multimodal import PhotoAnalysisResult
from app.schemas.plan import (
    DecisionOutput,
    TodayPlanRequest,
    TodayPlanResponse,
)
from app.services.mystic_copy_service import MysticCopyService
from app.services.rhythm_context_service import RhythmContextService

logger = logging.getLogger("gymai.plan")


class PlanService:
    def __init__(
        self,
        plan_engine,
        safety_engine,
        recovery_engine,
        weather_service,
        rhythm_service,
        encouragement_service,
        workout_history_service,
        mystic_copy_service=None,
        rhythm_context_service=None,
        multimodal_service=None,
        user_service=None,
        db=None,
    ):
        self.plan_engine = plan_engine
        self.safety_engine = safety_engine
        self.recovery_engine = recovery_engine
        self.weather_service = weather_service
        self.rhythm_service = rhythm_service
        self.encouragement_service = encouragement_service
        self.mystic_copy_service = mystic_copy_service or MysticCopyService()
        self.workout_history_service = workout_history_service
        self.rhythm_context_service = rhythm_context_service or RhythmContextService()
        self.multimodal_service = multimodal_service
        self.user_service = user_service
        self.db = db

    @staticmethod
    def _decision_output(decision: SafetyDecision) -> DecisionOutput:
        return DecisionOutput(
            should_train=decision.should_train,
            reason=decision.reason,
        )

    async def _resolve_photo_analysis(self, request: TodayPlanRequest) -> PhotoAnalysisResult | None:
        """如果请求包含 image_url 且没有 photo_analysis，自动调用视觉分析。"""
        if request.photo_analysis is not None:
            return request.photo_analysis

        if request.image_url and self.multimodal_service is not None:
            try:
                logger.info("auto-analyzing image_url for plan: %s", request.image_url[:80])
                result = await self.multimodal_service.photo_to_plan(request.image_url)
                logger.info("photo analysis result: equipment=%s confidence=%s", result.equipment, result.confidence)
                return result
            except Exception as exc:
                logger.warning("photo analysis failed, falling back: %s", exc)
                return None

        return None

    def _save_plan(
        self,
        *,
        user_id,
        title: str,
        plan_type: str,
        intensity: str | None,
        duration_min: int | None,
        source: str,
        plan_json: dict | None,
        rhythm_json: dict | None,
        safety_notes: list[str],
    ) -> str | None:
        if self.db is None:
            return None
        from datetime import date
        from uuid import uuid4

        from app.models.workout import WorkoutPlan

        existing_user = self.db.get(User, user_id)
        if existing_user is None:
            self.db.add(
                User(
                    id=user_id,
                    nickname=f"user-{str(user_id)[:8]}",
                    goal="general_fitness",
                    experience_level="beginner",
                )
            )
            self.db.flush()

        plan = WorkoutPlan(
            id=uuid4(),
            user_id=user_id,
            date=date.today(),
            title=title,
            plan_type=plan_type,
            intensity=intensity or "medium",
            duration_min=duration_min or 30,
            source=source,
            plan_json=plan_json or {},
            rhythm_json=rhythm_json or {},
            safety_notes=safety_notes,
        )
        self.db.add(plan)
        self.db.flush()
        return str(plan.id)

    async def generate_today_plan(self, request: TodayPlanRequest) -> TodayPlanResponse:
        weather = await self.weather_service.get_weather(request.location)
        history_summary = self.workout_history_service.get_recent_summary(request.user_id)
        recovery = self.recovery_engine.estimate_recovery(request.manual_state, history_summary=history_summary)

        # 加载用户画像
        user_profile = None
        if self.user_service is not None:
            user_profile = self.user_service.get_profile_dict(request.user_id)

        safety_decision = self.safety_engine.check(
            weather=weather,
            recovery=recovery,
            manual_state=request.manual_state,
            history_summary=history_summary,
        )

        # 照片分析 → 设备覆盖（手动 equipment_override 优先）
        photo_analysis = await self._resolve_photo_analysis(request)
        resolved_equipment_override = request.equipment_override
        if resolved_equipment_override is None and photo_analysis is not None:
            resolved_equipment_override = photo_analysis.equipment_override

        # 构建环境描述来源文本
        environment_source = None
        if photo_analysis is not None and photo_analysis.equipment_override and request.equipment_override is None:
            # 只有照片分析实际生效时才设置 environment_source
            env_summary = photo_analysis.environment_summary
            equipment_text = "、".join(photo_analysis.equipment)
            if env_summary:
                environment_source = env_summary
            else:
                environment_source = f"根据照片识别到的器械（{equipment_text}），已调整训练计划。"

        if not safety_decision.should_train:
            rest_context = self.rhythm_context_service.build_rest_context(
                decision_reason=safety_decision.reason,
                recovery=recovery,
                weather=weather,
                history_summary=history_summary,
            )
            if photo_analysis is not None:
                rest_context = rest_context.model_copy(
                    update={
                        "environment_source": environment_source,
                        "photo_summary": photo_analysis.environment_summary,
                        "photo_equipment": list(photo_analysis.equipment_override or photo_analysis.equipment or []),
                    }
                )
            rhythm = (
                self.rhythm_service.generate_rest_rhythm(
                    rest_context
                )
                if request.rhythm_mode
                else None
            )
            main_copy = self.mystic_copy_service.generate_rest_copy(rest_context)
            encouragement = self.encouragement_service.generate_rest_encouragement(
                reason=safety_decision.reason,
                recovery=recovery,
                user_profile=user_profile,
                history_summary=history_summary,
            )
            plan_id = self._save_plan(
                user_id=request.user_id,
                title="今日宜：恢复调整",
                plan_type="rest",
                intensity=None,
                duration_min=None,
                source="rule_engine",
                plan_json=None,
                rhythm_json=rhythm.model_dump() if rhythm else None,
                safety_notes=safety_decision.safety_notes,
            )
            return TodayPlanResponse(
                plan_id=plan_id,
                title="今日宜：恢复调整",
                main_copy=main_copy.main_copy,
                main_copy_tone=main_copy.tone,
                decision=self._decision_output(safety_decision),
                rhythm=rhythm,
                workout=None,
                safety_notes=safety_decision.safety_notes,
                encouragement=encouragement,
                environment_source=environment_source,
            )

        workout = self.plan_engine.generate(
            recovery=recovery,
            weather=weather,
            equipment_override=resolved_equipment_override,
            available_minutes=request.manual_state.available_minutes,
            history_summary=history_summary,
            user_profile=user_profile,
        )

        training_context = self.rhythm_context_service.build_training_context(
            decision_reason=safety_decision.reason,
            recovery=recovery,
            weather=weather,
            workout=workout,
            history_summary=history_summary,
        )
        if photo_analysis is not None:
            training_context = training_context.model_copy(
                update={
                    "environment_source": environment_source,
                    "photo_summary": photo_analysis.environment_summary,
                    "photo_equipment": list(photo_analysis.equipment_override or photo_analysis.equipment or []),
                }
            )

        rhythm = None
        if request.rhythm_mode:
            rhythm = self.rhythm_service.generate_training_rhythm(training_context)

        main_copy = self.mystic_copy_service.generate_training_copy(training_context)

        encouragement = self.encouragement_service.generate_training_encouragement(
            workout=workout,
            recovery=recovery,
            user_profile=user_profile,
            history_summary=history_summary,
        )

        plan_id = self._save_plan(
            user_id=request.user_id,
            title=workout.title,
            plan_type="training",
            intensity=workout.intensity,
            duration_min=workout.duration_min,
            source="llm" if self.plan_engine.llm_client is not None else "rule_engine",
            plan_json=workout.model_dump() if hasattr(workout, "model_dump") else None,
            rhythm_json=rhythm.model_dump() if rhythm and hasattr(rhythm, "model_dump") else None,
            safety_notes=safety_decision.safety_notes,
        )

        return TodayPlanResponse(
            plan_id=plan_id,
            title=workout.title,
            main_copy=main_copy.main_copy,
            main_copy_tone=main_copy.tone,
            decision=self._decision_output(safety_decision),
            rhythm=rhythm,
            workout=workout,
            safety_notes=safety_decision.safety_notes,
            encouragement=encouragement,
            environment_source=environment_source,
        )

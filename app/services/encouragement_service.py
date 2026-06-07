import logging

from app.schemas.encouragement import EncouragementOutput
from app.services.encouragement_prompt_service import EncouragementPromptService

logger = logging.getLogger("gymai.encouragement")


class EncouragementService:
    def __init__(
        self,
        llm_client=None,
        prompt_service: EncouragementPromptService | None = None,
    ):
        self.llm_client = llm_client
        self.prompt_service = prompt_service or EncouragementPromptService()

    # ─── LLM 尝试 ──────────────────────────────

    def _try_llm_training(self, *, context: dict) -> str | None:
        if self.llm_client is None:
            return None
        prompt = self.prompt_service.build_training_prompt(**context)
        try:
            result: EncouragementOutput = self.llm_client.generate_structured_json(
                system_prompt=self.prompt_service.TRAINING_SYSTEM_PROMPT,
                user_prompt=prompt,
                output_model=EncouragementOutput,
            )
            if result and result.message:
                logger.info("llm training encouragement generated: %s", result.message[:40])
                return result.message
        except Exception as exc:
            logger.warning("llm training encouragement failed, fallback: %s", exc)
        return None

    def _try_llm_rest(self, *, context: dict) -> str | None:
        if self.llm_client is None:
            return None
        prompt = self.prompt_service.build_rest_prompt(**context)
        try:
            result: EncouragementOutput = self.llm_client.generate_structured_json(
                system_prompt=self.prompt_service.REST_SYSTEM_PROMPT,
                user_prompt=prompt,
                output_model=EncouragementOutput,
            )
            if result and result.message:
                logger.info("llm rest encouragement generated: %s", result.message[:40])
                return result.message
        except Exception as exc:
            logger.warning("llm rest encouragement failed, fallback: %s", exc)
        return None

    # ─── 训练鼓励 ──────────────────────────────

    def generate_training_encouragement(
        self,
        *,
        workout,
        recovery: dict,
        user_profile: dict | None = None,
        history_summary: dict | None = None,
    ) -> str:
        goal = (user_profile or {}).get("goal", "general_fitness")
        experience_level = (user_profile or {}).get("experience_level", "beginner")
        continuous_days = (history_summary or {}).get("continuous_training_days", 0)
        total_records = (history_summary or {}).get("total_completed_records", 0)
        workout_items = getattr(workout, "items", [])
        workout_intensity = getattr(workout, "intensity", "medium")
        workout_duration = getattr(workout, "duration_min", 30)

        llm_context = {
            "goal": goal,
            "experience_level": experience_level,
            "recovery_level": recovery.get("level", "normal"),
            "intensity": workout_intensity,
            "exercise_count": len(workout_items),
            "duration_min": workout_duration,
            "continuous_days": continuous_days,
            "total_records": total_records,
        }

        llm_result = self._try_llm_training(context=llm_context)
        if llm_result is not None:
            return llm_result

        return self._rule_training_encouragement(recovery)

    def generate_rest_encouragement(
        self,
        *,
        reason: str = "",
        recovery: dict | None = None,
        user_profile: dict | None = None,
        history_summary: dict | None = None,
    ) -> str:
        goal = (user_profile or {}).get("goal", "general_fitness")
        recovery_level = (recovery or {}).get("level", "normal")
        continuous_days = (history_summary or {}).get("continuous_training_days", 0)
        total_records = (history_summary or {}).get("total_completed_records", 0)

        llm_context = {
            "reason": reason or "需要恢复调整",
            "recovery_level": recovery_level,
            "continuous_days": continuous_days,
            "total_records": total_records,
            "goal": goal,
        }

        llm_result = self._try_llm_rest(context=llm_context)
        if llm_result is not None:
            return llm_result

        return self._rule_rest_encouragement()

    # ─── 规则回退 ──────────────────────────────

    @staticmethod
    def _rule_training_encouragement(recovery: dict) -> str:
        if recovery.get("level") == "good":
            return "今天状态不错，但真正重要的是稳定完成，而不是一次练到极限。"
        if recovery.get("level") == "normal":
            return "今天按计划完成就很好。稳定训练会慢慢拉开差距。"
        return "今天降低强度不是退步，而是在为下一次更好地训练做准备。"

    @staticmethod
    def _rule_rest_encouragement() -> str:
        return "休息不是偷懒。恢复好了，下一次训练才更有质量。"

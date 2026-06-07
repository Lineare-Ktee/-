from __future__ import annotations

import logging
from datetime import date
from typing import Any

from app.schemas.plan import WorkoutItem, WorkoutOutput
from app.services.exercise_service import ExerciseService
from app.services.plan_prompt_service import PlanPromptService

logger = logging.getLogger("gymai.plan_engine")

GOAL_LABELS = {
    "gain_muscle": "增肌",
    "lose_fat": "减脂",
    "general_fitness": "健身",
    "strength": "力量",
    "endurance": "耐力",
}

TARGET_GROUP_LABELS = {
    "chest": "胸宫稳练",
    "back": "背势归位",
    "legs": "腿根扎稳",
    "shoulders": "肩锋舒展",
    "arms": "臂线流转",
    "core": "中宫收束",
}

VALID_TARGET_GROUPS = ("chest", "back", "legs", "shoulders", "arms", "core")

GOAL_INTENSITY_OFFSET = {
    "gain_muscle": 0,
    "lose_fat": -1,
    "general_fitness": 0,
    "strength": 1,
    "endurance": -1,
}

GOAL_SETS_REPS: dict[str, dict] = {
    "gain_muscle": {"sets": 4, "reps": "8-12", "rest": 90},
    "lose_fat": {"sets": 4, "reps": "12-15", "rest": 45},
    "general_fitness": {"sets": 3, "reps": "10-12", "rest": 60},
    "strength": {"sets": 5, "reps": "5-8", "rest": 120},
    "endurance": {"sets": 3, "reps": "15-20", "rest": 30},
}

EXPERIENCE_TIP_COUNT = {
    "beginner": 3,
    "intermediate": 2,
    "advanced": 1,
}

BIG_MUSCLE_GROUPS = {"chest", "back", "legs"}
MIN_REPEAT_GAP_DAYS = 3
MYSTIC_WEATHER_BIAS = {
    "storm": {"back": 3, "core": 2},
    "rain": {"back": 3, "core": 2},
    "humid": {"back": 3, "core": 1},
    "heat": {"shoulders": 2, "arms": 2, "chest": 1},
    "hot": {"shoulders": 2, "arms": 2, "chest": 1},
    "cold": {"legs": 3, "back": 1},
    "dry": {"legs": 2, "arms": 1},
    "wind": {"core": 2, "back": 1},
}


class PlanEngine:
    def __init__(
        self,
        exercise_service: ExerciseService,
        llm_client: Any | None = None,
        prompt_service: PlanPromptService | None = None,
    ):
        self.exercise_service = exercise_service
        self.llm_client = llm_client
        self.prompt_service = prompt_service or PlanPromptService()

    @staticmethod
    def _goal_label(goal: str) -> str:
        return GOAL_LABELS.get(goal, "健身")

    @staticmethod
    def _days_since_group_training(group: str, history_summary: dict | None) -> int:
        summary = history_summary or {}
        by_group = summary.get("group_days_since_last_training") or {}
        if group in by_group:
            try:
                return max(0, int(by_group[group]))
            except (TypeError, ValueError):
                pass

        last_group = summary.get("group_last_training_date") or {}
        last_training_date = last_group.get(group)
        if not last_training_date:
            return 999

        try:
            parsed = date.fromisoformat(last_training_date)
        except ValueError:
            return 999
        return max(0, (date.today() - parsed).days)

    @staticmethod
    def _science_score(group: str, history_summary: dict | None) -> tuple[int, str | None]:
        summary = history_summary or {}
        weekly_counts = summary.get("muscle_group_counts", {}) or {}
        weekly_count = int(weekly_counts.get(group, 0) or 0)
        days_since = PlanEngine._days_since_group_training(group, summary)

        if days_since < MIN_REPEAT_GAP_DAYS:
            return (-10_000, f"同部位冷却期剩余 {MIN_REPEAT_GAP_DAYS - days_since} 天")
        if group in BIG_MUSCLE_GROUPS and weekly_count >= 1:
            return (-10_000, "大肌群本周已达一次上限")

        score = min(days_since, 14) * 10
        score += max(0, 3 - weekly_count) * 6
        if group in BIG_MUSCLE_GROUPS:
            score += 3
        return score, None

    @staticmethod
    def _mystic_score(group: str, weather: dict, equipment: list[str]) -> int:
        score = 0
        weather_tag = str(weather.get("weather_tag") or weather.get("condition") or "").lower()
        weather_text = f"{weather_tag} {weather.get('condition', '')}".lower()

        for keyword, bias_map in MYSTIC_WEATHER_BIAS.items():
            if keyword in weather_text:
                score += bias_map.get(group, 0)

        if weather.get("extreme_weather"):
            score += {"core": 2, "back": 1}.get(group, 0)

        day_cycle_group = VALID_TARGET_GROUPS[date.today().toordinal() % len(VALID_TARGET_GROUPS)]
        if group == day_cycle_group:
            score += 4

        if "dumbbell" in equipment:
            score += {"chest": 1, "back": 1, "shoulders": 1, "arms": 1}.get(group, 0)
        if "bodyweight" in equipment:
            score += {"legs": 1, "core": 1}.get(group, 0)
        return score

    @staticmethod
    def _pick_target_group(equipment: list[str], history_summary: dict | None, weather: dict | None = None) -> str:
        summary = history_summary or {}
        weather = weather or {}
        candidates = []
        relaxed_candidates = []

        for index, group in enumerate(VALID_TARGET_GROUPS):
            science_score, blocked_reason = PlanEngine._science_score(group, summary)
            mystic_score = PlanEngine._mystic_score(group, weather, equipment)
            total_score = science_score + mystic_score
            item = (total_score, science_score, mystic_score, -index, group)
            if blocked_reason is None:
                candidates.append(item)
            else:
                relaxed_candidates.append(item)

        pool = candidates or relaxed_candidates
        if not pool:
            return VALID_TARGET_GROUPS[0]
        return max(pool)[-1]

    @staticmethod
    def _title_for_group(group: str, equipment: list[str], goal: str) -> str:
        goal_label = GOAL_LABELS.get(goal, "健身")
        label = TARGET_GROUP_LABELS.get(group, f"{group}稳练")
        equipment_hint = ""
        if "dumbbell" in equipment:
            equipment_hint = " · 哑铃顺势"
        elif "bodyweight" in equipment:
            equipment_hint = " · 徒手守势"
        return f"今日宜：{label} · {goal_label}{equipment_hint}"

    def _resolve_intensity(self, recovery_score: int, goal: str) -> str:
        base = "medium"
        if recovery_score < 50:
            base = "low"
        elif recovery_score > 80:
            base = "high"
        offset = GOAL_INTENSITY_OFFSET.get(goal, 0)
        levels = ["low", "low", "medium", "medium", "high", "high"]
        base_idx = levels.index(base) if base in levels else 2
        clamped_idx = max(0, min(len(levels) - 1, base_idx + offset))
        return levels[clamped_idx]

    def _enrich_items(self, items: list[WorkoutItem]) -> list[WorkoutItem]:
        """LLM 返回的动作可能缺少动画和要点，从数据库补充。"""
        enriched = []
        for item in items:
            exercises = self.exercise_service.list_exercises(muscle_group=None, equipment=None)
            match = next((e for e in exercises if e.name == item.exercise_name), None)
            if match:
                enriched.append(
                    WorkoutItem(
                        exercise_name=item.exercise_name,
                        sets=item.sets,
                        reps=item.reps,
                        rest_seconds=item.rest_seconds,
                        animation_url=match.animation_url,
                        tips=match.tips if not item.tips else item.tips,
                    )
                )
            else:
                # LLM 幻觉了动作名 → 保留但标记为无详情
                enriched.append(item)
        return enriched

    def _exercise_catalog_text(self, equipment: list[str]) -> str:
        """生成可用的动作列表文本，供 LLM 选择。"""
        for eq in equipment:
            exercises = self.exercise_service.list_exercises(equipment=eq)
            if exercises:
                break
        else:
            exercises = self.exercise_service.list_exercises(equipment=None)

        if not exercises:
            return "暂无可用动作数据。"

        grouped: dict[str, list[str]] = {}
        for ex in exercises:
            grouped.setdefault(ex.muscle_group, []).append(ex.name)

        lines = []
        for group, names in grouped.items():
            lines.append(f"  {group}: {', '.join(names)}")
        return "\n".join(lines)

    def _resolve_equipment_pool(self, equipment_override: list[str] | None) -> list[str]:
        equipment = equipment_override or ["bodyweight", "dumbbell"]
        normalized = []
        for item in equipment:
            if item not in normalized:
                normalized.append(item)
        if "bodyweight" not in normalized:
            normalized.append("bodyweight")
        return normalized

    def _filter_items_to_target_group(self, items: list[WorkoutItem], target_group: str) -> list[WorkoutItem]:
        exercises = self.exercise_service.list_exercises(muscle_group=None, equipment=None)
        exercise_lookup = {exercise.name: exercise for exercise in exercises}
        filtered = [
            item
            for item in items
            if exercise_lookup.get(item.exercise_name) and exercise_lookup[item.exercise_name].muscle_group == target_group
        ]
        return filtered

    def _fallback_items_for_group(
        self,
        *,
        target_group: str,
        equipment: list[str],
        goal: str,
        experience_level: str,
        recovery_score: int,
        available_minutes: int,
        history_summary: dict | None,
        weather: dict,
        user_profile: dict | None,
    ) -> WorkoutOutput:
        del weather
        intensity = self._resolve_intensity(recovery_score, goal)
        sets_reps = GOAL_SETS_REPS.get(goal, GOAL_SETS_REPS["general_fitness"])
        tip_count = EXPERIENCE_TIP_COUNT.get(experience_level, 2)

        preferred_equipment = "dumbbell" if "dumbbell" in equipment else "bodyweight"
        exercises = self.exercise_service.list_exercises(
            muscle_group=target_group,
            equipment=preferred_equipment,
        )
        if not exercises:
            exercises = self.exercise_service.list_exercises(
                muscle_group=target_group,
                equipment=None,
            )
        if not exercises:
            exercises = self.exercise_service.list_exercises(
                muscle_group=None,
                equipment=preferred_equipment,
            )

        exercises = exercises[:4]
        items = [
            WorkoutItem(
                exercise_name=exercise.name,
                sets=sets_reps["sets"],
                reps=sets_reps["reps"],
                rest_seconds=sets_reps["rest"],
                animation_url=exercise.animation_url,
                tips=exercise.tips[:tip_count] if exercise.tips else [],
            )
            for exercise in exercises[:3]
        ]
        title = self._title_for_group(target_group, equipment, goal)

        return WorkoutOutput(
            title=title,
            target_group=target_group,
            duration_min=available_minutes,
            intensity=intensity,
            items=items,
        )

    def _try_llm_generate(
        self,
        *,
        recovery: dict,
        weather: dict,
        equipment_override: list[str] | None,
        available_minutes: int,
        history_summary: dict | None = None,
        user_profile: dict | None = None,
    ) -> WorkoutOutput | None:
        if self.llm_client is None:
            return None

        goal = (user_profile or {}).get("goal", "general_fitness")
        experience_level = (user_profile or {}).get("experience_level", "beginner")
        equipment = equipment_override or ["bodyweight", "dumbbell"]
        target_group = self._pick_target_group(equipment, history_summary, weather)
        exercise_catalog = self._exercise_catalog_text(equipment)

        manual_state = {
            "sleep_quality": "normal",
            "soreness_level": 0,
        }

        prompt = self.prompt_service.build_prompt(
            goal=goal,
            experience_level=experience_level,
            age=(user_profile or {}).get("age"),
            gender=(user_profile or {}).get("gender"),
            recovery_score=int(recovery.get("score", 70)),
            recovery_level=recovery.get("level", "normal"),
            sleep_quality=manual_state["sleep_quality"],
            soreness_level=manual_state["soreness_level"],
            weather_condition=weather.get("condition", "正常"),
            temperature=weather.get("temperature"),
            heat_risk=weather.get("heat_risk", "low"),
            extreme_weather=weather.get("extreme_weather", False),
            available_minutes=available_minutes,
            equipment=equipment,
            history_summary=history_summary,
            exercise_catalog_text=exercise_catalog,
            target_group=target_group,
        )

        try:
            logger.info("llm plan generation attempt start")
            result: WorkoutOutput = self.llm_client.generate_structured_json(
                system_prompt=self.prompt_service.SYSTEM_PROMPT,
                user_prompt=prompt,
                output_model=WorkoutOutput,
            )
            logger.info("llm plan generation success items=%s", len(result.items))

            # 补充动作详情
            result.items = self._enrich_items(result.items)
            if result.target_group not in VALID_TARGET_GROUPS or result.target_group != target_group:
                result.target_group = target_group
            filtered_items = self._filter_items_to_target_group(result.items, result.target_group)
            if filtered_items:
                result.items = filtered_items[:3]
                if len(result.items) < 2:
                    fallback = self._fallback_items_for_group(
                        target_group=result.target_group,
                        equipment=equipment,
                        goal=goal,
                        experience_level=experience_level,
                        recovery_score=int(recovery.get("score", 70)),
                        available_minutes=available_minutes,
                        history_summary=history_summary,
                        weather=weather,
                        user_profile=user_profile,
                    )
                    result.items = fallback.items
                    result.duration_min = fallback.duration_min
                    result.intensity = fallback.intensity
                    result.title = fallback.title if not result.title.startswith("今日宜：") else result.title
            else:
                fallback = self._fallback_items_for_group(
                    target_group=result.target_group,
                    equipment=equipment,
                    goal=goal,
                    experience_level=experience_level,
                    recovery_score=int(recovery.get("score", 70)),
                    available_minutes=available_minutes,
                    history_summary=history_summary,
                    weather=weather,
                    user_profile=user_profile,
                )
                result.items = fallback.items
                result.duration_min = fallback.duration_min
                result.intensity = fallback.intensity
                if not result.title.startswith("今日宜："):
                    result.title = fallback.title
            if not result.title.startswith("今日宜："):
                result.title = self._title_for_group(result.target_group, equipment, goal)
            return result

        except Exception as exc:
            logger.warning("llm plan generation failed, fallback to rules: %s", exc)
            return None

    def generate(
        self,
        recovery: dict,
        weather: dict,
        equipment_override: list[str] | None,
        available_minutes: int,
        history_summary: dict | None = None,
        user_profile: dict | None = None,
    ) -> WorkoutOutput:
        # 优先尝试 LLM 生成
        llm_result = self._try_llm_generate(
            recovery=recovery,
            weather=weather,
            equipment_override=equipment_override,
            available_minutes=available_minutes,
            history_summary=history_summary,
            user_profile=user_profile,
        )
        if llm_result is not None:
            return llm_result

        # LLM 不可用或失败 → 规则回退
        return self._rule_generate(
            recovery=recovery,
            weather=weather,
            equipment_override=equipment_override,
            available_minutes=available_minutes,
            history_summary=history_summary,
            user_profile=user_profile,
        )

    def _rule_generate(
        self,
        recovery: dict,
        weather: dict,
        equipment_override: list[str] | None,
        available_minutes: int,
        history_summary: dict | None = None,
        user_profile: dict | None = None,
    ) -> WorkoutOutput:
        goal = (user_profile or {}).get("goal", "general_fitness")
        experience_level = (user_profile or {}).get("experience_level", "beginner")

        intensity = self._resolve_intensity(recovery["score"], goal)
        equipment = self._resolve_equipment_pool(equipment_override)
        target_group = self._pick_target_group(equipment, history_summary, weather)
        fallback = self._fallback_items_for_group(
            target_group=target_group,
            equipment=equipment,
            goal=goal,
            experience_level=experience_level,
            recovery_score=recovery["score"],
            available_minutes=available_minutes,
            history_summary=history_summary,
            weather=weather,
            user_profile=user_profile,
        )
        return fallback

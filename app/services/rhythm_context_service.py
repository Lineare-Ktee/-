from datetime import date

from app.data.rhythm_mappings import (
    get_five_element_for_group,
    get_solar_term_profile,
    get_zhouyi_profile,
)
from app.schemas.plan import RhythmContext


class RhythmContextService:
    @staticmethod
    def _theme_hint(
        *,
        should_train: bool,
        recovery_level: str,
        history_bias: str,
        heat_risk: str,
    ) -> str:
        if not should_train or recovery_level == "poor":
            return "恢复蓄力"
        if history_bias.startswith("rotate_from_"):
            return "稳中轮换"
        if recovery_level == "good" and heat_risk not in {"medium", "high"}:
            return "稳定推进"
        return "稳中控制"

    @staticmethod
    def _dominant_groups(history_summary: dict) -> list[str]:
        counts = history_summary.get("muscle_group_counts", {})
        ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
        return [group for group, count in ranked if count > 0]

    @staticmethod
    def _history_bias(
        dominant_muscle_groups: list[str],
        target_group: str | None,
        recent_muscle_group_counts: dict[str, int],
    ) -> str:
        if not dominant_muscle_groups or not target_group:
            return "balanced"

        dominant_group = dominant_muscle_groups[0]
        dominant_count = recent_muscle_group_counts.get(dominant_group, 0)
        target_count = recent_muscle_group_counts.get(target_group, 0)
        if dominant_group != target_group and dominant_count >= 2 and target_count < dominant_count:
            return f"rotate_from_{dominant_group}"
        return "balanced"

    def build_training_context(
        self,
        *,
        decision_reason: str,
        recovery: dict,
        weather: dict,
        workout,
        history_summary: dict,
        as_of_date: date | None = None,
    ) -> RhythmContext:
        recent_muscle_group_counts = history_summary.get("muscle_group_counts", {})
        dominant_muscle_groups = self._dominant_groups(history_summary)
        target_group = getattr(workout, "target_group", None)
        history_bias = self._history_bias(
            dominant_muscle_groups=dominant_muscle_groups,
            target_group=target_group,
            recent_muscle_group_counts=recent_muscle_group_counts,
        )
        element_profile = get_five_element_for_group(target_group)
        solar_term_profile = get_solar_term_profile(as_of_date or date.today())
        theme_hint = self._theme_hint(
            should_train=True,
            recovery_level=recovery["level"],
            history_bias=history_bias,
            heat_risk=weather.get("heat_risk", "low"),
        )
        zhouyi_profile = get_zhouyi_profile(theme_hint)

        return RhythmContext(
            should_train=True,
            decision_reason=decision_reason,
            recovery_level=recovery["level"],
            recovery_score=int(recovery["score"]),
            weather_tag=weather.get("weather_tag", "balanced"),
            extreme_weather=weather.get("extreme_weather", False),
            temperature=weather.get("temperature"),
            air_quality_level=weather.get("air_quality_level", weather.get("air_quality", "good")),
            heat_risk=weather.get("heat_risk", "low"),
            humidity_level=weather.get("humidity_level", "normal"),
            rain_risk=weather.get("rain_risk", "low"),
            target_group=target_group,
            workout_intensity=getattr(workout, "intensity", None),
            workout_duration=getattr(workout, "duration_min", None),
            recent_muscle_group_counts=recent_muscle_group_counts,
            recent_total_completed_records=history_summary.get("total_completed_records", 0),
            continuous_training_days=history_summary.get("continuous_training_days", 0),
            recent_high_effort_count=history_summary.get("recent_high_effort_count", 0),
            dominant_muscle_groups=dominant_muscle_groups,
            history_bias=history_bias,
            five_element=element_profile["element"],
            five_element_label=element_profile["label"],
            solar_term=solar_term_profile["term"],
            solar_term_slug=solar_term_profile["slug"],
            solar_term_guidance=solar_term_profile["guidance"],
            zhouyi_hexagram_name=zhouyi_profile["name"],
            zhouyi_hexagram_slug=zhouyi_profile["slug"],
            zhouyi_hexagram_symbol=zhouyi_profile["symbol"],
            zhouyi_guidance=zhouyi_profile["guidance"],
        )

    def build_rest_context(
        self,
        *,
        decision_reason: str,
        recovery: dict,
        weather: dict,
        history_summary: dict,
        as_of_date: date | None = None,
    ) -> RhythmContext:
        solar_term_profile = get_solar_term_profile(as_of_date or date.today())
        zhouyi_profile = get_zhouyi_profile("恢复蓄力")
        return RhythmContext(
            should_train=False,
            decision_reason=decision_reason,
            recovery_level=recovery["level"],
            recovery_score=int(recovery["score"]),
            weather_tag=weather.get("weather_tag", "balanced"),
            extreme_weather=weather.get("extreme_weather", False),
            temperature=weather.get("temperature"),
            air_quality_level=weather.get("air_quality_level", weather.get("air_quality", "good")),
            heat_risk=weather.get("heat_risk", "low"),
            humidity_level=weather.get("humidity_level", "normal"),
            rain_risk=weather.get("rain_risk", "low"),
            recent_muscle_group_counts=history_summary.get("muscle_group_counts", {}),
            recent_total_completed_records=history_summary.get("total_completed_records", 0),
            continuous_training_days=history_summary.get("continuous_training_days", 0),
            recent_high_effort_count=history_summary.get("recent_high_effort_count", 0),
            dominant_muscle_groups=self._dominant_groups(history_summary),
            history_bias="balanced",
            five_element="earth",
            five_element_label="土行",
            solar_term=solar_term_profile["term"],
            solar_term_slug=solar_term_profile["slug"],
            solar_term_guidance=solar_term_profile["guidance"],
            zhouyi_hexagram_name=zhouyi_profile["name"],
            zhouyi_hexagram_slug=zhouyi_profile["slug"],
            zhouyi_hexagram_symbol=zhouyi_profile["symbol"],
            zhouyi_guidance=zhouyi_profile["guidance"],
        )

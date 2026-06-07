from app.data.rhythm_mappings import get_zhouyi_profile
from app.schemas.plan import MysticSignalProfile, RhythmContext


class MysticSignalEngine:
    @staticmethod
    def _coerce_context(context: RhythmContext | dict) -> RhythmContext:
        if isinstance(context, RhythmContext):
            return context
        return RhythmContext.model_validate(context)

    @staticmethod
    def infer_theme(context: RhythmContext | dict) -> str:
        resolved = context if isinstance(context, RhythmContext) else RhythmContext.model_validate(context)
        if not resolved.should_train or resolved.recovery_level == "poor":
            return "恢复蓄力"
        if resolved.history_bias.startswith("rotate_from_"):
            return "稳中轮换"
        if resolved.recovery_level == "good" and resolved.heat_risk not in {"medium", "high"}:
            return "稳定推进"
        return "稳中控制"

    def fuse(self, context: RhythmContext | dict) -> MysticSignalProfile:
        resolved = self._coerce_context(context)
        theme = self.infer_theme(resolved)
        zhouyi_profile = get_zhouyi_profile(theme)

        fusion_tags: list[str] = []
        if resolved.should_train:
            if resolved.recovery_level == "good":
                fusion_tags.append("recovery_good")
            elif resolved.recovery_level == "normal":
                fusion_tags.append("recovery_normal")
            else:
                fusion_tags.append("recovery_protect")
        else:
            fusion_tags.extend(["rest", "recovery_protect"])

        if resolved.history_bias.startswith("rotate_from_"):
            fusion_tags.append("history_rotation")
        if resolved.continuous_training_days >= 3 or resolved.recent_high_effort_count >= 2:
            fusion_tags.append("load_watch")
        if resolved.heat_risk in {"medium", "high"} or resolved.weather_tag in {"humid_heat", "heat"}:
            fusion_tags.append("weather_heat")
        if resolved.air_quality_level == "poor":
            fusion_tags.append("air_caution")
        if resolved.extreme_weather:
            fusion_tags.append("weather_block")
        if resolved.five_element:
            fusion_tags.append(f"element_{resolved.five_element}")
        if resolved.solar_term_slug:
            fusion_tags.append(f"solar_term_{resolved.solar_term_slug}")
        fusion_tags.append(f"zhouyi_{zhouyi_profile['slug']}")

        risk_level = "low"
        if theme == "恢复蓄力":
            risk_level = "high"
        elif "load_watch" in fusion_tags or "weather_heat" in fusion_tags:
            risk_level = "medium"

        narrative_focus = {
            "稳定推进": "先稳住，再加码",
            "稳中控制": "先守稳，再渐进",
            "稳中轮换": "先轮换，再推进",
            "恢复蓄力": "先恢复，再蓄势",
        }[theme]

        prompt_clues = [
            f"主题：{theme}",
            f"周易：{zhouyi_profile['name']}（{zhouyi_profile['symbol']}）",
            f"五行：{resolved.five_element_label or '土行'}",
            f"节气：{resolved.solar_term or '当下'}",
            f"叙事重点：{narrative_focus}",
        ]

        return MysticSignalProfile(
            theme=theme,
            risk_level=risk_level,
            fusion_tags=fusion_tags,
            narrative_focus=narrative_focus,
            zhouyi_hexagram_name=zhouyi_profile["name"],
            zhouyi_hexagram_slug=zhouyi_profile["slug"],
            zhouyi_hexagram_symbol=zhouyi_profile["symbol"],
            zhouyi_guidance=zhouyi_profile["guidance"],
            prompt_clues=prompt_clues,
        )

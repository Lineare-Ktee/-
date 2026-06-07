from app.data.rhythm_mappings import GROUP_LABELS, THEME_PROFILES, WEATHER_TONE_HINTS
from app.engines.mystic_signal_engine import MysticSignalEngine
from app.schemas.plan import RhythmContext, RhythmOutput
from app.services.rhythm_prompt_service import RhythmPromptService


class RhythmService:
    def __init__(
        self,
        signal_engine: MysticSignalEngine | None = None,
        llm_client=None,
        prompt_service: RhythmPromptService | None = None,
    ):
        self.signal_engine = signal_engine or MysticSignalEngine()
        self.llm_client = llm_client
        self.prompt_service = prompt_service or RhythmPromptService(signal_engine=self.signal_engine)

    @classmethod
    def _group_label(cls, group: str | None) -> str:
        if not group:
            return "对应部位"
        return GROUP_LABELS.get(group, group)

    @staticmethod
    def _coerce_context(context: RhythmContext | dict) -> RhythmContext:
        if isinstance(context, RhythmContext):
            return context
        return RhythmContext.model_validate(context)

    def _try_llm_training_rhythm(self, context: RhythmContext) -> RhythmOutput | None:
        if self.llm_client is None:
            return None
        prompt = self.prompt_service.build_training_prompt(context)
        try:
            return self.llm_client.generate_structured_json(
                system_prompt=prompt["system_prompt"],
                user_prompt=prompt["user_prompt"],
                output_model=RhythmOutput,
            )
        except Exception:
            return None

    def _try_llm_rest_rhythm(self, context: RhythmContext) -> RhythmOutput | None:
        if self.llm_client is None:
            return None
        prompt = self.prompt_service.build_rest_prompt(context)
        try:
            return self.llm_client.generate_structured_json(
                system_prompt=prompt["system_prompt"],
                user_prompt=prompt["user_prompt"],
                output_model=RhythmOutput,
            )
        except Exception:
            return None

    def generate_training_rhythm(self, context: RhythmContext | dict) -> RhythmOutput:
        resolved = self._coerce_context(context)
        llm_result = self._try_llm_training_rhythm(resolved)
        if llm_result is not None:
            return llm_result

        profile = self.signal_engine.fuse(resolved)
        source_tags = list(profile.fusion_tags)

        if profile.theme == "稳中轮换":
            dominant_group = resolved.dominant_muscle_groups[0] if resolved.dominant_muscle_groups else None
            explanation = (
                f"当前节律主题为「稳中轮换」，{resolved.solar_term or '当下'}阶段宜顺势整节奏。"
                f"{resolved.five_element_label or '该部位'}偏重推进与承接，周易取"
                f"{profile.zhouyi_hexagram_name}（{profile.zhouyi_hexagram_symbol}），{profile.zhouyi_guidance}"
                f" 近期{self._group_label(dominant_group)}"
                f"训练占比更高，今天更适合轮换到{self._group_label(resolved.target_group)}，把节奏稳住。"
            )
        elif profile.theme == "稳定推进":
            explanation = (
                f"当前节律主题为「稳定推进」，{resolved.solar_term or '当下'}阶段"
                f"{resolved.solar_term_guidance or '宜稳定推进。'} 周易取"
                f"{profile.zhouyi_hexagram_name}（{profile.zhouyi_hexagram_symbol}），{profile.zhouyi_guidance}"
                f" 恢复状态良好，适合按计划稳定推进训练。"
            )
        else:
            explanation = (
                f"当前节律主题为「{profile.theme}」，{resolved.solar_term or '当下'}阶段"
                f"{resolved.solar_term_guidance or '宜先稳再进。'} 周易取"
                f"{profile.zhouyi_hexagram_name}（{profile.zhouyi_hexagram_symbol}），{profile.zhouyi_guidance}"
                f" 先把动作质量和训练节奏守住，再逐步推进。"
            )

        if "load_watch" in source_tags:
            explanation += " 近期训练频率偏高，今天不要急着层层加码。"
        if "weather_heat" in source_tags:
            explanation += f" {WEATHER_TONE_HINTS.get(resolved.weather_tag, '天气波动较大，宜保守安排。')}"

        theme_profile = THEME_PROFILES[profile.theme]
        yi = list(theme_profile["yi_base"])
        if resolved.target_group:
            yi[0] = f"{self._group_label(resolved.target_group)}训练"
        if "weather_heat" in source_tags:
            yi.append("补水降温")
        if "load_watch" in source_tags:
            yi.append("留有余量")

        ji = list(theme_profile["ji_base"])
        if "history_rotation" in source_tags:
            ji.append("重复堆同一肌群")
        if "weather_heat" in source_tags:
            ji.append("闷热环境硬顶强度")

        return RhythmOutput(
            theme=profile.theme,
            yi=yi,
            ji=ji,
            explanation=explanation,
            risk_level=profile.risk_level,
            source_tags=source_tags + (["rule_fallback"] if self.llm_client is not None else []),
        )

    def generate_rest_rhythm(self, context: RhythmContext | dict) -> RhythmOutput:
        resolved = self._coerce_context(context)
        llm_result = self._try_llm_rest_rhythm(resolved)
        if llm_result is not None:
            return llm_result

        profile = self.signal_engine.fuse(resolved)
        source_tags = list(profile.fusion_tags)

        explanation = "今日不宜强练，先把恢复、补水和睡眠质量照顾好。"
        if resolved.decision_reason:
            explanation = (
                f"{resolved.decision_reason} 当前节气为{resolved.solar_term or '当下'}，"
                f"{resolved.solar_term_guidance or '宜把恢复放在前面。'} 周易取"
                f"{profile.zhouyi_hexagram_name}（{profile.zhouyi_hexagram_symbol}），"
                f"{profile.zhouyi_guidance} 今日更适合恢复蓄力。"
            )

        return RhythmOutput(
            theme="恢复蓄力",
            yi=list(THEME_PROFILES["恢复蓄力"]["yi_base"]),
            ji=list(THEME_PROFILES["恢复蓄力"]["ji_base"]),
            explanation=explanation,
            risk_level=profile.risk_level,
            source_tags=source_tags + (["rule_fallback"] if self.llm_client is not None else []),
        )

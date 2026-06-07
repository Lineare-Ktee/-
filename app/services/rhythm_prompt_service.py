from app.engines.mystic_signal_engine import MysticSignalEngine
from app.schemas.plan import RhythmContext


class RhythmPromptService:
    def __init__(self, signal_engine: MysticSignalEngine | None = None):
        self.signal_engine = signal_engine or MysticSignalEngine()

    @staticmethod
    def _coerce_context(context: RhythmContext | dict) -> RhythmContext:
        if isinstance(context, RhythmContext):
            return context
        return RhythmContext.model_validate(context)

    def build_training_prompt(self, context: RhythmContext | dict) -> dict:
        resolved = self._coerce_context(context)
        profile = self.signal_engine.fuse(resolved)

        system_prompt = (
            "你是健身节律文案助手。请基于提供的训练上下文输出严格 JSON，字段必须包含 "
            "theme, yi, ji, explanation, risk_level, source_tags, style_version。"
            ' 请直接返回合法的 json 对象，例如 {"theme":"","yi":[],"ji":[],"explanation":"","risk_level":"low","source_tags":[],"style_version":"llm_v1"}。'
            " explanation 使用简洁中文，不要神化、不要医疗化、不要使用紫微、不要提及星宿系统。"
            " 文风要与今日计划主文案一致：先起势，再落点，最后收束成今天宜怎么练。"
            " 周易、五行、节气只作为语义解释层，不可推翻训练与安全结论。"
        )
        user_prompt = (
            f"训练主题：{profile.theme}\n"
            f"周易卦象：{profile.zhouyi_hexagram_name}（{profile.zhouyi_hexagram_symbol}）\n"
            f"周易提示：{profile.zhouyi_guidance}\n"
            f"五行：{resolved.five_element_label or '土行'}\n"
            f"节气：{resolved.solar_term or '当下'}，提示：{resolved.solar_term_guidance or '宜先稳再进。'}\n"
            f"训练目标肌群：{resolved.target_group or '综合'}\n"
            f"恢复等级：{resolved.recovery_level}（{resolved.recovery_score}）\n"
            f"历史倾向：{resolved.history_bias}\n"
            f"天气标签：{resolved.weather_tag}\n"
            f"照片来源：{resolved.environment_source or '无'}\n"
            f"照片摘要：{resolved.photo_summary or '无'}\n"
            f"叙事重点：{profile.narrative_focus}\n"
            "请给出适合今天训练建议的节律文案。"
        )

        return {
            "system_prompt": system_prompt,
            "user_prompt": user_prompt,
            "metadata": {
                "theme": profile.theme,
                "risk_level": profile.risk_level,
                "fusion_tags": profile.fusion_tags,
                "zhouyi_hexagram_name": profile.zhouyi_hexagram_name,
            },
        }

    def build_rest_prompt(self, context: RhythmContext | dict) -> dict:
        resolved = self._coerce_context(context)
        profile = self.signal_engine.fuse(resolved)

        system_prompt = (
            "你是健身节律文案助手。请基于提供的恢复上下文输出严格 JSON，字段必须包含 "
            "theme, yi, ji, explanation, risk_level, source_tags, style_version。"
            ' 请直接返回合法的 json 对象，例如 {"theme":"","yi":[],"ji":[],"explanation":"","risk_level":"high","source_tags":[],"style_version":"llm_v1"}。'
            " explanation 使用简洁中文，不要神化、不要医疗化、不要使用紫微、不要提及星宿系统。"
            " 文风要与今日计划主文案一致，但要更短、更像收束后的节气判断。"
            " 周易、五行、节气只作为解释层，不可改变今天不建议正式训练的结论。"
        )
        user_prompt = (
            f"训练主题：{profile.theme}\n"
            f"周易卦象：{profile.zhouyi_hexagram_name}（{profile.zhouyi_hexagram_symbol}）\n"
            f"周易提示：{profile.zhouyi_guidance}\n"
            f"五行：{resolved.five_element_label or '土行'}\n"
            f"节气：{resolved.solar_term or '当下'}，提示：{resolved.solar_term_guidance or '宜把恢复放在前面。'}\n"
            f"恢复等级：{resolved.recovery_level}（{resolved.recovery_score}）\n"
            f"天气标签：{resolved.weather_tag}\n"
            f"照片来源：{resolved.environment_source or '无'}\n"
            f"照片摘要：{resolved.photo_summary or '无'}\n"
            f"叙事重点：{profile.narrative_focus}\n"
            "请给出适合今天恢复建议的节律文案。"
        )

        return {
            "system_prompt": system_prompt,
            "user_prompt": user_prompt,
            "metadata": {
                "theme": profile.theme,
                "risk_level": profile.risk_level,
                "fusion_tags": profile.fusion_tags,
                "zhouyi_hexagram_name": profile.zhouyi_hexagram_name,
            },
        }

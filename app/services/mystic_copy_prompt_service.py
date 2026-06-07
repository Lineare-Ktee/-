from __future__ import annotations

from app.data.rhythm_mappings import GROUP_LABELS
from app.engines.mystic_signal_engine import MysticSignalEngine
from app.schemas.plan import RhythmContext


class MysticCopyPromptService:
    """构建今日计划主文案的 LLM Prompt。"""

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
        target_label = GROUP_LABELS.get(resolved.target_group or "", "对应部位")

        system_prompt = (
            "你是健身玄学主文案助手。请根据提供的上下文输出严格 JSON，字段必须包含 "
            "main_copy, tone, source_tags, style_version。"
            ' 请直接返回合法的 json 对象，例如 {"main_copy":"...","tone":"水气旺盛","source_tags":[],"style_version":"llm_v1"}。'
            " main_copy 必须是 4-6 行中文短句，像今日宜练的宣言。"
            " 写法必须先起势再落点：第1行写天气或气机，第2-4行写“主什么、通什么、显什么”的递进，第最后一行必须原样使用收束句，不得改写。"
            " 优先使用直接、短促、宣告式句子，不要散文化，不要堆形容词，不要神神叨叨，不要医疗化，不要使用紫微，不要提及星宿系统。"
            " 内容要和今日计划主肌群、天气、恢复、历史倾向保持一致。"
        )
        user_prompt = (
            f"训练主题：{profile.theme}\n"
            f"今日主肌群：{resolved.target_group or '综合'}\n"
            f"天气标签：{resolved.weather_tag}\n"
            f"热风险：{resolved.heat_risk}\n"
            f"湿度：{resolved.humidity_level}\n"
            f"降雨风险：{resolved.rain_risk}\n"
            f"恢复等级：{resolved.recovery_level}（{resolved.recovery_score}）\n"
            f"历史倾向：{resolved.history_bias}\n"
            f"五行：{resolved.five_element_label or '土行'}\n"
            f"节气：{resolved.solar_term or '当下'}，提示：{resolved.solar_term_guidance or '宜先稳再进。'}\n"
            f"周易卦象：{resolved.zhouyi_hexagram_name}（{resolved.zhouyi_hexagram_symbol}）\n"
            f"周易提示：{resolved.zhouyi_guidance}\n"
            f"叙事重点：{profile.narrative_focus}\n"
            f"照片来源：{resolved.environment_source or '无'}\n"
            f"照片摘要：{resolved.photo_summary or '无'}\n"
            f"照片器械：{', '.join(resolved.photo_equipment) if resolved.photo_equipment else '无'}\n"
            f"收束句：故今日当修{target_label}。\n"
            "请写出适合今日计划主文案的玄学短文，必须最终落到今天该修哪个主部位。"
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
            "你是健身玄学主文案助手。请根据提供的恢复上下文输出严格 JSON，字段必须包含 "
            "main_copy, tone, source_tags, style_version。"
            ' 请直接返回合法的 json 对象，例如 {"main_copy":"...","tone":"恢复蓄力","source_tags":[],"style_version":"llm_v1"}。'
            " main_copy 必须是 3-5 行中文短句，先说明今日不宜强练，再把重心落到恢复、补水、睡眠或轻量活动。"
            " 优先使用直接、短促、宣告式句子，不要散文化，不要堆形容词，不要神化、不要医疗化、不要使用紫微，不要提及星宿系统。"
        )
        user_prompt = (
            f"训练主题：{profile.theme}\n"
            f"恢复等级：{resolved.recovery_level}（{resolved.recovery_score}）\n"
            f"天气标签：{resolved.weather_tag}\n"
            f"热风险：{resolved.heat_risk}\n"
            f"湿度：{resolved.humidity_level}\n"
            f"降雨风险：{resolved.rain_risk}\n"
            f"节气：{resolved.solar_term or '当下'}，提示：{resolved.solar_term_guidance or '宜把恢复放在前面。'}\n"
            f"周易卦象：{resolved.zhouyi_hexagram_name}（{resolved.zhouyi_hexagram_symbol}）\n"
            f"周易提示：{resolved.zhouyi_guidance}\n"
            f"叙事重点：{profile.narrative_focus}\n"
            f"照片来源：{resolved.environment_source or '无'}\n"
            f"照片摘要：{resolved.photo_summary or '无'}\n"
            "收束句：故今日宜养息蓄势。\n"
            "请写出适合今日恢复建议的玄学短文。"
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

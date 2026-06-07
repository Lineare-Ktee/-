from __future__ import annotations

import logging

from app.data.rhythm_mappings import GROUP_LABELS, WEATHER_TONE_HINTS
from app.engines.mystic_signal_engine import MysticSignalEngine
from app.schemas.mystic_copy import MysticCopyOutput
from app.schemas.plan import RhythmContext
from app.services.mystic_copy_prompt_service import MysticCopyPromptService

logger = logging.getLogger("gymai.mystic_copy")


class MysticCopyService:
    def __init__(
        self,
        *,
        signal_engine: MysticSignalEngine | None = None,
        llm_client=None,
        prompt_service: MysticCopyPromptService | None = None,
    ):
        self.signal_engine = signal_engine or MysticSignalEngine()
        self.llm_client = llm_client
        self.prompt_service = prompt_service or MysticCopyPromptService(signal_engine=self.signal_engine)

    @staticmethod
    def _coerce_context(context: RhythmContext | dict) -> RhythmContext:
        if isinstance(context, RhythmContext):
            return context
        return RhythmContext.model_validate(context)

    @staticmethod
    def _group_label(group: str | None) -> str:
        if not group:
            return "对应部位"
        return GROUP_LABELS.get(group, group)

    @staticmethod
    def _weather_theme(weather_tag: str, target_group: str | None) -> str:
        if target_group == "back":
            if weather_tag in {"rainy", "humid_heat", "storm", "wet", "water"}:
                return "水气旺盛"
            return "流动开背"
        if target_group == "legs":
            return "土厚载物"
        if target_group == "shoulders":
            return "雷鸣承势"
        if target_group == "chest":
            return "风起前庭"
        if target_group == "arms":
            return "金气收束"
        return "中宫收束"

    def _build_rule_copy(self, context: RhythmContext) -> MysticCopyOutput:
        target_group = context.target_group or "core"
        target_label = self._group_label(target_group)
        weather_tag = context.weather_tag or "balanced"
        tone = self._weather_theme(weather_tag, target_group)
        body_focus = {
            "back": "背阔",
            "chest": "胸阔",
            "legs": "下盘",
            "shoulders": "肩宽",
            "arms": "臂线",
            "core": "中宫",
        }.get(target_group, target_label)

        templates = {
            "back": [
                "今日水气旺盛。",
                "水主流动。",
                "流动则通。",
                f"通则{body_focus}。",
                f"{body_focus}则显壮。",
                "显壮则自拍好看。",
                "故今日当修背部。",
            ],
            "legs": [
                "土厚而载万物。",
                "今日下盘气运极盛。",
                "深蹲星闪耀于南天。",
                "腿举宫大开。",
                "股四头肌即将迎来命运转折点。",
                "故今日当修腿部。",
            ],
            "shoulders": [
                "雷鸣于天。",
                "双肩承势。",
                "今日若举铁。",
                "肩宽可增三分气场。",
                "故今日当修肩部。",
            ],
            "chest": [
                "今日风气上扬。",
                "风主开阔。",
                "开阔则胸廓。",
                "胸廓则气场自开。",
                "故今日当修胸部。",
            ],
            "arms": [
                "金气收束。",
                "臂线待成。",
                "今日卷起袖口。",
                "二头与三头同修。",
                "故今日当修手臂。",
            ],
            "core": [
                "中宫安定。",
                "气沉丹田。",
                "今日收束发力。",
                "核心稳，则万法皆稳。",
                "故今日当修核心。",
            ],
        }

        lines = templates.get(target_group, templates["core"])
        if weather_tag in {"humid_heat", "storm", "rainy"} and target_group in {"back", "legs"}:
            lines.insert(1, WEATHER_TONE_HINTS.get(weather_tag, "天气有变，宜稳不宜躁。"))

        main_copy = "\n".join(lines)
        source_tags = ["rule_fallback", f"weather_{weather_tag}", f"target_{target_group}"]
        return MysticCopyOutput(main_copy=main_copy, tone=tone, source_tags=source_tags, style_version="v1")

    @staticmethod
    def _looks_like_targeted_copy(main_copy: str, *, target_group: str | None, rest: bool = False) -> bool:
        lines = [line.strip() for line in main_copy.splitlines() if line.strip()]
        if rest:
            return 3 <= len(lines) <= 5 and any("恢复" in line or "养息" in line for line in lines)

        target_label = GROUP_LABELS.get(target_group or "", "对应部位")
        if not (5 <= len(lines) <= 6):
            return False
        if not lines[-1].startswith("故今日当修"):
            return False
        if target_label not in lines[-1]:
            return False
        return True

    def _try_llm_training_copy(self, context: RhythmContext) -> MysticCopyOutput | None:
        if self.llm_client is None:
            return None
        prompt = self.prompt_service.build_training_prompt(context)
        try:
            result = self.llm_client.generate_structured_json(
                system_prompt=prompt["system_prompt"],
                user_prompt=prompt["user_prompt"],
                output_model=MysticCopyOutput,
            )
            if not self._looks_like_targeted_copy(result.main_copy, target_group=context.target_group):
                logger.warning("llm training mystic copy too loose, fallback to rule template")
                return None
            return result
        except Exception as exc:
            logger.warning("llm training mystic copy failed, fallback: %s", exc)
            return None

    def _try_llm_rest_copy(self, context: RhythmContext) -> MysticCopyOutput | None:
        if self.llm_client is None:
            return None
        prompt = self.prompt_service.build_rest_prompt(context)
        try:
            result = self.llm_client.generate_structured_json(
                system_prompt=prompt["system_prompt"],
                user_prompt=prompt["user_prompt"],
                output_model=MysticCopyOutput,
            )
            if not self._looks_like_targeted_copy(result.main_copy, target_group=context.target_group, rest=True):
                logger.warning("llm rest mystic copy too loose, fallback to rule template")
                return None
            return result
        except Exception as exc:
            logger.warning("llm rest mystic copy failed, fallback: %s", exc)
            return None

    def generate_training_copy(self, context: RhythmContext | dict) -> MysticCopyOutput:
        resolved = self._coerce_context(context)
        llm_result = self._try_llm_training_copy(resolved)
        if llm_result is not None:
            return llm_result
        return self._build_rule_copy(resolved)

    def generate_rest_copy(self, context: RhythmContext | dict) -> MysticCopyOutput:
        resolved = self._coerce_context(context)
        llm_result = self._try_llm_rest_copy(resolved)
        if llm_result is not None:
            return llm_result

        return MysticCopyOutput(
            main_copy="\n".join(
                [
                    "今日气机收敛。",
                    "先把恢复放在前面。",
                    "补水、睡眠、轻松走动，都是正经训练的一部分。",
                    "故今日宜养息蓄势。",
                ]
            ),
            tone="恢复蓄力",
            source_tags=["rule_fallback", f"weather_{resolved.weather_tag}", "rest"],
            style_version="v1",
        )

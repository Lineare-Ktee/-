from app.engines.mystic_signal_engine import MysticSignalEngine
from app.schemas.plan import RhythmOutput
from app.services.rhythm_prompt_service import RhythmPromptService
from app.services.rhythm_service import RhythmService


class StubLLMClient:
    def __init__(self, result=None, error: Exception | None = None):
        self.result = result
        self.error = error
        self.calls: list[dict] = []

    def generate_structured_json(self, *, system_prompt, user_prompt, output_model):
        self.calls.append(
            {
                "system_prompt": system_prompt,
                "user_prompt": user_prompt,
                "output_model": output_model,
            }
        )
        if self.error:
            raise self.error
        return self.result


def test_rhythm_service_prefers_llm_output_when_client_available() -> None:
    llm_client = StubLLMClient(
        result=RhythmOutput(
            theme="稳中轮换",
            yi=["腿部训练", "留有余量"],
            ji=["重复堆同一肌群"],
            explanation="LLM 生成的节律解释。",
            risk_level="medium",
            source_tags=["llm_generated", "zhouyi_fu"],
            style_version="llm_v1",
        )
    )
    service = RhythmService(
        signal_engine=MysticSignalEngine(),
        llm_client=llm_client,
        prompt_service=RhythmPromptService(),
    )

    rhythm = service.generate_training_rhythm(
        {
            "should_train": True,
            "recovery_level": "normal",
            "recovery_score": 58,
            "weather_tag": "humid_heat",
            "heat_risk": "medium",
            "target_group": "legs",
            "history_bias": "rotate_from_chest",
            "continuous_training_days": 3,
            "recent_high_effort_count": 2,
            "dominant_muscle_groups": ["chest"],
            "five_element": "wood",
            "five_element_label": "木行",
            "solar_term": "芒种",
            "solar_term_slug": "mangzhong",
            "solar_term_guidance": "宜收心定节奏，先稳再进。",
            "zhouyi_hexagram_name": "复卦",
            "zhouyi_hexagram_slug": "fu",
            "zhouyi_hexagram_symbol": "地雷复",
            "zhouyi_guidance": "有节奏地回转调整，再图推进。",
        }
    )

    assert rhythm.explanation == "LLM 生成的节律解释。"
    assert llm_client.calls


def test_rhythm_service_falls_back_to_rules_when_llm_fails() -> None:
    llm_client = StubLLMClient(error=RuntimeError("llm unavailable"))
    service = RhythmService(
        signal_engine=MysticSignalEngine(),
        llm_client=llm_client,
        prompt_service=RhythmPromptService(),
    )

    rhythm = service.generate_training_rhythm(
        {
            "should_train": True,
            "recovery_level": "normal",
            "recovery_score": 58,
            "weather_tag": "humid_heat",
            "heat_risk": "medium",
            "target_group": "legs",
            "history_bias": "rotate_from_chest",
            "continuous_training_days": 3,
            "recent_high_effort_count": 2,
            "dominant_muscle_groups": ["chest"],
            "five_element": "wood",
            "five_element_label": "木行",
            "solar_term": "芒种",
            "solar_term_slug": "mangzhong",
            "solar_term_guidance": "宜收心定节奏，先稳再进。",
            "zhouyi_hexagram_name": "复卦",
            "zhouyi_hexagram_slug": "fu",
            "zhouyi_hexagram_symbol": "地雷复",
            "zhouyi_guidance": "有节奏地回转调整，再图推进。",
        }
    )

    assert "复卦" in rhythm.explanation
    assert rhythm.style_version == "v1"


def test_rhythm_service_marks_rule_fallback_when_llm_unavailable() -> None:
    llm_client = StubLLMClient(error=RuntimeError("llm unavailable"))
    service = RhythmService(
        signal_engine=MysticSignalEngine(),
        llm_client=llm_client,
        prompt_service=RhythmPromptService(),
    )

    rhythm = service.generate_rest_rhythm(
        {
            "should_train": False,
            "recovery_level": "poor",
            "recovery_score": 24,
            "weather_tag": "storm",
            "extreme_weather": True,
            "five_element": "earth",
            "five_element_label": "土行",
            "solar_term": "大雪",
            "solar_term_slug": "daxue",
            "solar_term_guidance": "宜养护恢复系统，避免高疲劳堆积。",
            "zhouyi_hexagram_name": "坤卦",
            "zhouyi_hexagram_slug": "kun",
            "zhouyi_hexagram_symbol": "坤为地",
            "zhouyi_guidance": "以静蓄势，以养为先。",
            "decision_reason": "当前恢复状态较差，不建议进行正式训练。",
        }
    )

    assert "rule_fallback" in rhythm.source_tags

from app.engines.mystic_signal_engine import MysticSignalEngine
from app.schemas.mystic_copy import MysticCopyOutput
from app.services.mystic_copy_prompt_service import MysticCopyPromptService
from app.services.mystic_copy_service import MysticCopyService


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


def test_mystic_copy_service_builds_back_day_water_style_copy() -> None:
    service = MysticCopyService(signal_engine=MysticSignalEngine())

    copy = service.generate_training_copy(
        {
            "should_train": True,
            "recovery_level": "normal",
            "recovery_score": 56,
            "weather_tag": "humid_heat",
            "heat_risk": "medium",
            "humidity_level": "high",
            "rain_risk": "low",
            "target_group": "back",
            "history_bias": "balanced",
            "five_element": "water",
            "five_element_label": "水行",
            "solar_term": "芒种",
            "solar_term_guidance": "宜收心定节奏，先稳再进。",
            "zhouyi_hexagram_name": "复卦",
            "zhouyi_hexagram_symbol": "地雷复",
            "zhouyi_guidance": "有节奏地回转调整，再图推进。",
        }
    )

    assert isinstance(copy, MysticCopyOutput)
    assert "水气旺盛" in copy.main_copy
    assert "背部" in copy.main_copy
    assert copy.tone == "水气旺盛"
    assert "rule_fallback" in copy.source_tags


def test_mystic_copy_service_prefers_llm_output_when_client_available() -> None:
    llm_client = StubLLMClient(
        result=MysticCopyOutput(
            main_copy="今日水气旺盛。\n水主流动。\n流动则通。\n通则背阔。\n故今日当修背部。",
            tone="水气旺盛",
            source_tags=["llm_generated", "water_flow"],
            style_version="llm_v1",
        )
    )
    service = MysticCopyService(
        signal_engine=MysticSignalEngine(),
        llm_client=llm_client,
        prompt_service=MysticCopyPromptService(),
    )

    copy = service.generate_training_copy(
        {
            "should_train": True,
            "recovery_level": "normal",
            "recovery_score": 56,
            "weather_tag": "humid_heat",
            "heat_risk": "medium",
            "humidity_level": "high",
            "rain_risk": "low",
            "target_group": "back",
            "history_bias": "balanced",
            "five_element": "water",
            "five_element_label": "水行",
            "solar_term": "芒种",
            "solar_term_guidance": "宜收心定节奏，先稳再进。",
            "zhouyi_hexagram_name": "复卦",
            "zhouyi_hexagram_symbol": "地雷复",
            "zhouyi_guidance": "有节奏地回转调整，再图推进。",
        }
    )

    assert copy.main_copy.startswith("今日水气旺盛")
    assert llm_client.calls

from app.services.mystic_copy_prompt_service import MysticCopyPromptService


def test_mystic_copy_prompt_mentions_weather_target_group_and_photo_context() -> None:
    service = MysticCopyPromptService()

    prompt = service.build_training_prompt(
        {
            "should_train": True,
            "recovery_level": "normal",
            "recovery_score": 58,
            "weather_tag": "humid_heat",
            "heat_risk": "medium",
            "target_group": "back",
            "history_bias": "balanced",
            "dominant_muscle_groups": ["chest"],
            "five_element": "water",
            "five_element_label": "水行",
            "solar_term": "芒种",
            "solar_term_guidance": "宜收心定节奏，先稳再进。",
            "zhouyi_hexagram_name": "复卦",
            "zhouyi_hexagram_symbol": "地雷复",
            "zhouyi_guidance": "有节奏地回转调整，再图推进。",
            "environment_source": "室内空地，适合徒手训练。",
            "photo_summary": "照片里光线偏暗，但器械清晰。",
            "photo_equipment": ["dumbbell", "bodyweight"],
        }
    )

    assert "main_copy" in prompt["system_prompt"]
    assert "今日主肌群：back" in prompt["user_prompt"]
    assert "照片来源：室内空地，适合徒手训练。" in prompt["user_prompt"]
    assert "芒种" in prompt["user_prompt"]
    assert prompt["metadata"]["theme"] == "稳中控制"

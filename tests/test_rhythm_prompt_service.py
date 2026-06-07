from app.services.rhythm_prompt_service import RhythmPromptService


def test_rhythm_prompt_service_builds_llm_prompt_from_mystic_profile() -> None:
    service = RhythmPromptService()

    prompt = service.build_training_prompt(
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
        }
    )

    assert "JSON" in prompt["system_prompt"]
    assert "复卦" in prompt["user_prompt"]
    assert "木行" in prompt["user_prompt"]
    assert "芒种" in prompt["user_prompt"]
    assert "不要使用紫微" in prompt["system_prompt"]
    assert "星宿系统" in prompt["system_prompt"]
    assert "主文案" in prompt["system_prompt"]
    assert prompt["metadata"]["theme"] == "稳中轮换"

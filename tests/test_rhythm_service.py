from app.schemas.plan import RhythmOutput
from app.services.rhythm_service import RhythmService


def test_rhythm_service_builds_training_rhythm_from_context() -> None:
    service = RhythmService()

    rhythm = service.generate_training_rhythm(
        {
            "should_train": True,
            "recovery_level": "normal",
            "recovery_score": 52,
            "weather_tag": "humid_heat",
            "heat_risk": "medium",
            "target_group": "legs",
            "workout_intensity": "medium",
            "history_bias": "rotate_from_chest",
            "continuous_training_days": 3,
            "dominant_muscle_groups": ["chest"],
            "five_element": "wood",
            "five_element_label": "木行",
            "solar_term": "芒种",
            "solar_term_slug": "mangzhong",
            "solar_term_guidance": "宜收心定节奏，先稳再进。",
            "zhouyi_hexagram_name": "复卦",
            "zhouyi_hexagram_symbol": "地雷复",
            "zhouyi_guidance": "有节奏地回转调整，再图推进。",
        }
    )

    assert isinstance(rhythm, RhythmOutput)
    assert rhythm.theme == "稳中轮换"
    assert "history_rotation" in rhythm.source_tags
    assert "weather_heat" in rhythm.source_tags
    assert "load_watch" in rhythm.source_tags
    assert "element_wood" in rhythm.source_tags
    assert "solar_term_mangzhong" in rhythm.source_tags
    assert "zhouyi_fu" in rhythm.source_tags
    assert "轮换" in rhythm.explanation
    assert "木行" in rhythm.explanation
    assert "芒种" in rhythm.explanation
    assert "复卦" in rhythm.explanation


def test_rhythm_service_builds_rest_rhythm_from_context() -> None:
    service = RhythmService()

    rhythm = service.generate_rest_rhythm(
        {
            "should_train": False,
            "recovery_level": "poor",
            "recovery_score": 24,
            "weather_tag": "rainy",
            "air_quality_level": "poor",
            "decision_reason": "当前恢复状态较差，不建议进行正式训练。",
        }
    )

    assert isinstance(rhythm, RhythmOutput)
    assert rhythm.theme == "恢复蓄力"
    assert rhythm.risk_level == "high"
    assert "recovery_protect" in rhythm.source_tags
    assert "rest" in rhythm.source_tags
    assert "恢复" in rhythm.explanation

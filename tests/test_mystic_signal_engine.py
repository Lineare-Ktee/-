from app.engines.mystic_signal_engine import MysticSignalEngine


def test_mystic_signal_engine_fuses_training_signals_into_profile() -> None:
    engine = MysticSignalEngine()

    profile = engine.fuse(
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

    assert profile.theme == "稳中轮换"
    assert profile.zhouyi_hexagram_name == "复卦"
    assert profile.zhouyi_hexagram_symbol == "地雷复"
    assert "history_rotation" in profile.fusion_tags
    assert "weather_heat" in profile.fusion_tags
    assert "zhouyi_fu" in profile.fusion_tags
    assert profile.narrative_focus == "先轮换，再推进"


def test_mystic_signal_engine_fuses_rest_signals_into_profile() -> None:
    engine = MysticSignalEngine()

    profile = engine.fuse(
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
        }
    )

    assert profile.theme == "恢复蓄力"
    assert profile.zhouyi_hexagram_name == "坤卦"
    assert "rest" in profile.fusion_tags
    assert "weather_block" in profile.fusion_tags
    assert profile.narrative_focus == "先恢复，再蓄势"

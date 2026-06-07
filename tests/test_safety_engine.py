from app.engines.safety_engine import SafetyEngine
from app.schemas.plan import ManualStateInput


def test_safety_blocks_training_in_extreme_weather() -> None:
    engine = SafetyEngine()

    decision = engine.check(
        weather={"extreme_weather": True},
        recovery={"score": 80, "level": "good"},
        manual_state=ManualStateInput(sleep_quality="good", soreness_level=1, available_minutes=45),
    )

    assert decision.should_train is False
    assert "恶劣天气" in decision.reason


def test_safety_blocks_training_when_soreness_is_very_high() -> None:
    engine = SafetyEngine()

    decision = engine.check(
        weather={"extreme_weather": False},
        recovery={"score": 60, "level": "normal"},
        manual_state=ManualStateInput(sleep_quality="normal", soreness_level=8, available_minutes=45),
    )

    assert decision.should_train is False
    assert "酸痛" in decision.reason


def test_safety_blocks_training_when_recovery_score_is_too_low() -> None:
    engine = SafetyEngine()

    decision = engine.check(
        weather={"extreme_weather": False},
        recovery={"score": 20, "level": "poor"},
        manual_state=ManualStateInput(sleep_quality="poor", soreness_level=4, available_minutes=45),
    )

    assert decision.should_train is False
    assert "恢复状态较差" in decision.reason


def test_safety_allows_training_when_conditions_are_normal() -> None:
    engine = SafetyEngine()

    decision = engine.check(
        weather={"extreme_weather": False},
        recovery={"score": 68, "level": "normal"},
        manual_state=ManualStateInput(sleep_quality="normal", soreness_level=2, available_minutes=45),
    )

    assert decision.should_train is True
    assert decision.safety_notes


# ─── 疲劳累积检测 ─────────────────────────────


def test_safety_suggests_rest_for_5_day_streak_with_low_recovery() -> None:
    engine = SafetyEngine()

    decision = engine.check(
        weather={"extreme_weather": False},
        recovery={"score": 50, "level": "normal"},
        manual_state=ManualStateInput(sleep_quality="normal", soreness_level=3, available_minutes=45),
        history_summary={
            "continuous_training_days": 5,
            "recent_high_effort_count": 2,
            "total_completed_records": 10,
        },
    )

    assert decision.should_train is False
    assert "连续训练" in decision.reason


def test_safety_allows_training_with_5_day_streak_and_good_recovery() -> None:
    """连续 5 天但恢复良好 → 仍可训练。"""
    engine = SafetyEngine()

    decision = engine.check(
        weather={"extreme_weather": False},
        recovery={"score": 70, "level": "good"},
        manual_state=ManualStateInput(sleep_quality="good", soreness_level=1, available_minutes=45),
        history_summary={
            "continuous_training_days": 5,
            "recent_high_effort_count": 1,
            "total_completed_records": 15,
        },
    )

    assert decision.should_train is True


def test_safety_recommends_low_intensity_for_high_effort_fatigue() -> None:
    """近 7 天高强度 ≥3 次 + 恢复一般 → 建议降低强度。"""
    engine = SafetyEngine()

    decision = engine.check(
        weather={"extreme_weather": False},
        recovery={"score": 55, "level": "normal"},
        manual_state=ManualStateInput(sleep_quality="normal", soreness_level=3, available_minutes=45),
        history_summary={
            "continuous_training_days": 3,
            "recent_high_effort_count": 3,
            "total_completed_records": 8,
        },
    )

    assert decision.should_train is True
    assert "高强度训练较频繁" in decision.reason


def test_safety_no_history_no_effect() -> None:
    """无历史数据 → 不影响判断。"""
    engine = SafetyEngine()

    decision = engine.check(
        weather={"extreme_weather": False},
        recovery={"score": 68, "level": "normal"},
        manual_state=ManualStateInput(sleep_quality="normal", soreness_level=2, available_minutes=45),
        history_summary=None,
    )

    assert decision.should_train is True


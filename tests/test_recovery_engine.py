from app.engines.recovery_engine import RecoveryEngine
from app.schemas.plan import ManualStateInput


def test_recovery_score_is_good_when_sleep_good_and_soreness_low() -> None:
    engine = RecoveryEngine()

    recovery = engine.estimate_recovery(
        ManualStateInput(sleep_quality="good", soreness_level=1, available_minutes=45)
    )

    assert recovery["level"] == "good"
    assert recovery["score"] == 76


def test_recovery_score_is_normal_when_sleep_normal_and_soreness_medium() -> None:
    engine = RecoveryEngine()

    recovery = engine.estimate_recovery(
        ManualStateInput(sleep_quality="normal", soreness_level=5, available_minutes=45)
    )

    assert recovery["level"] == "normal"
    assert recovery["score"] == 50


def test_recovery_score_is_poor_when_sleep_poor_and_soreness_high() -> None:
    engine = RecoveryEngine()

    recovery = engine.estimate_recovery(
        ManualStateInput(sleep_quality="poor", soreness_level=8, available_minutes=45)
    )

    assert recovery["level"] == "poor"
    assert recovery["score"] == 13


def test_recovery_score_is_clamped_between_0_and_100() -> None:
    engine = RecoveryEngine()

    recovery = engine.estimate_recovery(
        ManualStateInput(sleep_quality="poor", soreness_level=10, available_minutes=45)
    )

    assert recovery["score"] == 5
    assert 0 <= recovery["score"] <= 100


# ─── 疲劳累积衰减 ─────────────────────────────


def test_recovery_deducts_for_long_streak() -> None:
    engine = RecoveryEngine()

    recovery = engine.estimate_recovery(
        ManualStateInput(sleep_quality="good", soreness_level=1, available_minutes=45),
        history_summary={
            "continuous_training_days": 5,
            "recent_high_effort_count": 2,
            "total_completed_records": 10,
        },
    )

    # 70 + 10 - 4 - (5-2)*3(=-9) - 2*3(=-6) = 61
    assert recovery["score"] == 61
    assert recovery["level"] == "normal"


def test_recovery_extra_deduction_for_novices() -> None:
    engine = RecoveryEngine()

    recovery = engine.estimate_recovery(
        ManualStateInput(sleep_quality="good", soreness_level=1, available_minutes=45),
        history_summary={
            "continuous_training_days": 3,
            "recent_high_effort_count": 1,
            "total_completed_records": 3,  # 新手 < 5
        },
    )

    # 70 + 10 - 4 - (3-2)*3(= -3) - 5(新手) = 68
    assert recovery["score"] == 68


def test_recovery_no_history_fatigue_unchanged() -> None:
    engine = RecoveryEngine()

    recovery = engine.estimate_recovery(
        ManualStateInput(sleep_quality="normal", soreness_level=2, available_minutes=45),
        history_summary=None,
    )

    assert recovery["score"] == 62


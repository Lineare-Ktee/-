from datetime import date

from app.schemas.plan import WorkoutOutput
from app.services.rhythm_context_service import RhythmContextService


def test_rhythm_context_service_derives_element_and_solar_term() -> None:
    service = RhythmContextService()

    context = service.build_training_context(
        decision_reason="当前状态允许进行训练，但应根据恢复情况控制强度。",
        recovery={"level": "normal", "score": 55},
        weather={
            "weather_tag": "balanced",
            "temperature": 24,
            "air_quality_level": "good",
            "heat_risk": "low",
            "humidity_level": "normal",
            "rain_risk": "low",
            "extreme_weather": False,
        },
        workout=WorkoutOutput(
            title="今日宜：徒手腿部基础训练",
            target_group="legs",
            duration_min=45,
            intensity="medium",
            items=[],
        ),
        history_summary={"muscle_group_counts": {}, "total_completed_records": 0},
        as_of_date=date(2026, 6, 6),
    )

    assert context.five_element == "wood"
    assert context.five_element_label == "木行"
    assert context.solar_term == "芒种"
    assert context.solar_term_guidance == "宜收心定节奏，先稳再进。"
    assert context.zhouyi_hexagram_name == "艮卦"
    assert context.zhouyi_hexagram_symbol == "艮为山"

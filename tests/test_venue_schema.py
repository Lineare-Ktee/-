import pytest

from app.schemas.plan import DecisionOutput, RhythmOutput, WorkoutItem, WorkoutOutput
from app.schemas.venue import VenueAssessmentResult, VenueFengshuiResponse, VenuePlanOutput


def test_venue_fengshui_response_contains_assessment_and_plan() -> None:
    response = VenueFengshuiResponse(
        assessment=VenueAssessmentResult(
            equipment=["dumbbell"],
            available_equipment=["dumbbell"],
            occupied_equipment=[],
            uncertain_equipment=[],
            fallback_equipment=["bodyweight"],
            equipment_confidence=0.9,
            venue_note="哑铃区空闲",
            environment_summary="器械充足",
            venue_recommendation="优先哑铃区",
            scene_tag="clear",
            source_mode="note",
        ),
        plan=VenuePlanOutput(
            title="场馆宜练：臂力强化 · 增肌",
            main_copy="今日金气收束。\n臂线当开。\n故今日当修手臂。",
            main_copy_tone="金气收束",
            decision=DecisionOutput(should_train=True, reason="状态允许训练"),
            rhythm=RhythmOutput(
                theme="金气收束",
                yi=["手臂训练"],
                ji=["重复堆叠"],
                explanation="今日宜稳中推进。",
                risk_level="low",
            ),
            workout=WorkoutOutput(
                title="场馆宜练：臂力强化 · 增肌",
                target_group="arms",
                duration_min=45,
                intensity="medium",
                items=[
                    WorkoutItem(
                        exercise_name="哑铃弯举",
                        sets=3,
                        reps="12-15",
                        rest_seconds=60,
                        tips=["上臂固定"],
                    )
                ],
            ),
            safety_notes=[],
            encouragement="稳稳来",
            venue_recommendation="优先哑铃区",
            venue_status="clear",
            adjustment_level="slight",
            source_tags=["venue", "weather_balanced"],
        ),
    )

    assert response.assessment.scene_tag == "clear"
    assert response.plan.adjustment_level == "slight"
    assert response.plan.workout is not None
    assert response.plan.workout.items[0].exercise_name == "哑铃弯举"

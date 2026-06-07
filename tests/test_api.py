from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_endpoint_returns_app_metadata() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "app_name": "GymAI Coach",
        "version": "0.1.0",
    }


def test_generate_today_plan_returns_mock_training_plan() -> None:
    response = client.post(
        "/api/v1/plans/today",
        json={
            "user_id": "11111111-1111-1111-1111-111111111111",
            "location": {
                "city": "Shanghai",
                "lat": 31.2304,
                "lon": 121.4737,
            },
            "manual_state": {
                "sleep_quality": "normal",
                "soreness_level": 2,
                "available_minutes": 45,
            },
            "equipment_override": ["dumbbell"],
            "rhythm_mode": True,
        },
    )

    body = response.json()

    assert response.status_code == 200
    assert body["decision"]["should_train"] is True
    assert body["plan_id"] is not None  # 计划已持久化
    assert body["main_copy"]
    assert body["main_copy_tone"]
    assert body["workout"]["intensity"] in {"low", "medium", "high"}
    assert len(body["workout"]["items"]) >= 1
    assert body["rhythm"]["yi"]
    assert body["rhythm"]["theme"]
    assert body["rhythm"]["source_tags"]
    assert body["rhythm"]["risk_level"] in {"low", "medium", "high"}
    assert body["encouragement"]


def test_workout_checkin_returns_feedback() -> None:
    response = client.post(
        "/api/v1/workouts/checkin",
        json={
            "user_id": "11111111-1111-1111-1111-111111111111",
            "plan_id": "22222222-2222-2222-2222-222222222222",
            "completed_items": [
                {
                    "exercise_name": "哑铃卧推",
                    "sets": 4,
                    "reps": 10,
                    "weight_kg": 20,
                }
            ],
            "perceived_effort": 7,
            "note": "感觉还可以",
        },
    )

    assert response.status_code == 200
    assert response.json()["ok"] is True
    assert response.json()["feedback"]


def test_exercises_endpoint_supports_filtering() -> None:
    response = client.get(
        "/api/v1/exercises",
        params={"muscle_group": "chest", "equipment": "dumbbell"},
    )

    body = response.json()

    assert response.status_code == 200
    assert len(body["items"]) >= 1
    assert all(item["muscle_group"] == "chest" for item in body["items"])
    assert all(item["equipment"] == "dumbbell" for item in body["items"])


def test_multimodal_equipment_detect_returns_mock_result() -> None:
    response = client.post(
        "/api/v1/multimodal/equipment-detect",
        json={
            "user_id": "11111111-1111-1111-1111-111111111111",
            "image_url": "https://example.com/gym.jpg",
        },
    )

    assert response.status_code == 200
    assert "equipment" in response.json()
    assert response.json()["confidence"] > 0


def test_generate_today_plan_returns_rest_response_for_high_soreness() -> None:
    response = client.post(
        "/api/v1/plans/today",
        json={
            "user_id": "11111111-1111-1111-1111-111111111111",
            "manual_state": {
                "sleep_quality": "poor",
                "soreness_level": 8,
                "available_minutes": 45,
            },
            "rhythm_mode": True,
        },
    )

    body = response.json()

    assert response.status_code == 200
    assert body["decision"]["should_train"] is False
    assert body["workout"] is None
    assert body["plan_id"] is not None  # 休息计划也持久化
    assert body["main_copy"]
    assert body["main_copy_tone"]
    assert body["rhythm"] is not None
    assert body["rhythm"]["theme"] == "恢复蓄力"


def test_generate_today_plan_omits_rhythm_when_rhythm_mode_false() -> None:
    response = client.post(
        "/api/v1/plans/today",
        json={
            "user_id": "11111111-1111-1111-1111-111111111111",
            "manual_state": {
                "sleep_quality": "normal",
                "soreness_level": 2,
                "available_minutes": 45,
            },
            "rhythm_mode": False,
        },
    )

    assert response.status_code == 200
    assert response.json()["rhythm"] is None


def test_generate_today_plan_supports_frontend_default_user_id() -> None:
    response = client.post(
        "/api/v1/plans/today",
        json={
            "user_id": "11111111-1111-4111-8111-111111111111",
            "manual_state": {
                "sleep_quality": "normal",
                "soreness_level": 2,
                "available_minutes": 45,
            },
            "rhythm_mode": False,
        },
    )

    body = response.json()

    assert response.status_code == 200
    assert body["plan_id"] is not None
    assert body["workout"] is not None
    assert body["workout"]["target_group"] in {"chest", "back", "legs", "shoulders", "arms", "core"}


def test_multimodal_body_goal_returns_mock_result() -> None:
    response = client.post(
        "/api/v1/multimodal/body-goal",
        json={
            "user_id": "11111111-1111-1111-1111-111111111111",
            "image_url": "https://example.com/selfie.jpg",
            "goal": "healthy_muscle_gain",
        },
    )

    body = response.json()

    assert response.status_code == 200
    assert body["asset_id"]
    assert body["output_url"].startswith("https://")


def test_multimodal_form_check_returns_mock_result() -> None:
    response = client.post(
        "/api/v1/multimodal/form-check",
        json={
            "user_id": "11111111-1111-1111-1111-111111111111",
            "exercise_name": "深蹲",
            "video_url": "https://example.com/squat.mp4",
        },
    )

    body = response.json()

    assert response.status_code == 200
    assert body["issues"]
    assert body["suggestions"]


def test_generate_today_plan_uses_workout_history_to_shift_recommendation() -> None:
    for _ in range(3):
        checkin_response = client.post(
            "/api/v1/workouts/checkin",
            json={
                "user_id": "33333333-3333-3333-3333-333333333333",
                "plan_id": None,
                "completed_items": [
                    {
                        "exercise_name": "哑铃卧推",
                        "sets": 4,
                        "reps": 10,
                        "weight_kg": 20,
                    }
                ],
                "perceived_effort": 7,
                "note": "胸部训练完成",
            },
        )
        assert checkin_response.status_code == 200

    response = client.post(
        "/api/v1/plans/today",
        json={
            "user_id": "33333333-3333-3333-3333-333333333333",
            "manual_state": {
                "sleep_quality": "normal",
                "soreness_level": 1,
                "available_minutes": 45,
            },
            "equipment_override": ["dumbbell"],
            "rhythm_mode": False,
        },
    )

    body = response.json()

    assert response.status_code == 200
    assert body["workout"] is not None
    assert body["workout"]["target_group"] != "chest"
    assert "胸" not in body["workout"]["title"]


def test_generate_today_plan_explains_history_rotation_in_rhythm() -> None:
    user_id = "44444444-4444-4444-4444-444444444444"

    for _ in range(3):
        checkin_response = client.post(
            "/api/v1/workouts/checkin",
            json={
                "user_id": user_id,
                "plan_id": None,
                "completed_items": [
                    {
                        "exercise_name": "哑铃卧推",
                        "sets": 4,
                        "reps": 10,
                        "weight_kg": 20,
                    }
                ],
                "perceived_effort": 8,
                "note": "胸部训练完成",
            },
        )
        assert checkin_response.status_code == 200

    response = client.post(
        "/api/v1/plans/today",
        json={
            "user_id": user_id,
            "manual_state": {
                "sleep_quality": "normal",
                "soreness_level": 2,
                "available_minutes": 45,
            },
            "equipment_override": ["dumbbell"],
            "rhythm_mode": True,
        },
    )

    body = response.json()

    assert response.status_code == 200
    assert body["rhythm"]["theme"] == "稳中轮换"
    assert "history_rotation" in body["rhythm"]["source_tags"]
    assert "轮换" in body["rhythm"]["explanation"]

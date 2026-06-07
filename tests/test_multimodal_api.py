from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_photo_analysis_endpoint_returns_structured_result() -> None:
    response = client.post(
        "/api/v1/multimodal/photo-analysis",
        json={
            "user_id": "11111111-1111-1111-1111-111111111111",
            "image_url": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAAB",
        },
    )

    body = response.json()

    assert response.status_code == 200
    assert body["equipment"]
    assert body["equipment_override"]
    assert body["confidence"] > 0
    assert body["environment_summary"]


def test_venue_fengshui_endpoint_accepts_note_only_context() -> None:
    response = client.post(
        "/api/v1/multimodal/venue-fengshui",
        json={
            "user_id": "11111111-1111-1111-1111-111111111111",
            "user_note": "哑铃架有人，哑铃区较空",
        },
    )

    body = response.json()

    assert response.status_code == 200
    assert body["assessment"]["occupied_equipment"]
    assert body["assessment"]["available_equipment"]
    assert body["assessment"]["fallback_equipment"]
    assert body["assessment"]["venue_recommendation"]
    assert body["assessment"]["venue_note"] == "哑铃架有人，哑铃区较空"
    assert body["plan"]["title"]


def test_venue_fengshui_endpoint_accepts_optional_image_url() -> None:
    response = client.post(
        "/api/v1/multimodal/venue-fengshui",
        json={
            "user_id": "11111111-1111-1111-1111-111111111111",
            "image_url": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAAB",
        },
    )

    body = response.json()

    assert response.status_code == 200
    assert "assessment" in body
    assert "plan" in body
    assert "available_equipment" in body["assessment"]
    assert "occupied_equipment" in body["assessment"]
    assert "uncertain_equipment" in body["assessment"]
    assert "venue_recommendation" in body["assessment"]


def test_venue_fengshui_endpoint_returns_plan_payload() -> None:
    response = client.post(
        "/api/v1/multimodal/venue-fengshui",
        json={
            "user_id": "11111111-1111-1111-1111-111111111111",
            "image_url": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAAB",
            "user_note": "哑铃区空闲，卧推架有人",
        },
    )

    body = response.json()

    assert response.status_code == 200
    assert "assessment" in body
    assert "plan" in body
    assert body["plan"]["title"]
    assert "main_copy" in body["plan"]
    assert "workout" in body["plan"]

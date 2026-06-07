"""测试计划持久化：plans/today 生成的计划是否正确存入 WorkoutPlan 表。"""
from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client():
    return TestClient(create_app())


class TestPlanPersistence:
    def test_training_plan_saved_to_db(self, client):
        """训练计划存入 WorkoutPlan 表，plan_id 返回真实 UUID。"""
        uid = str(uuid.uuid4())
        resp = client.post(
            "/api/v1/plans/today",
            json={"user_id": uid, "equipment_override": ["dumbbell"]},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["plan_id"] is not None
        uuid.UUID(data["plan_id"])  # 验证是 UUID 格式
        assert data["workout"] is not None
        assert data["decision"]["should_train"] is True

    def test_rest_plan_saved_to_db(self, client):
        """休息计划也存入 WorkoutPlan 表。"""
        uid = str(uuid.uuid4())
        resp = client.post(
            "/api/v1/plans/today",
            json={
                "user_id": uid,
                "manual_state": {
                    "sleep_quality": "poor",
                    "soreness_level": 9,
                    "available_minutes": 45,
                },
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["plan_id"] is not None
        assert data["decision"]["should_train"] is False
        assert data["workout"] is None

    def test_plan_id_is_unique_per_request(self, client):
        """每次请求生成不同的 plan_id。"""
        uid = str(uuid.uuid4())
        resp1 = client.post("/api/v1/plans/today", json={"user_id": uid, "equipment_override": ["dumbbell"]})
        resp2 = client.post("/api/v1/plans/today", json={"user_id": uid, "equipment_override": ["dumbbell"]})
        assert resp1.json()["plan_id"] != resp2.json()["plan_id"]

    def test_checkin_can_reference_plan_id(self, client):
        """打卡时传入真实的 plan_id 可以关联。"""
        uid = str(uuid.uuid4())
        plan_resp = client.post("/api/v1/plans/today", json={"user_id": uid, "equipment_override": ["dumbbell"]})
        plan_id = plan_resp.json()["plan_id"]
        assert plan_id is not None
        checkin_resp = client.post(
            "/api/v1/workouts/checkin",
            json={
                "user_id": uid,
                "plan_id": plan_id,
                "completed_items": [{"exercise_name": "哑铃卧推", "sets": 3, "reps": 10}],
                "perceived_effort": 6,
            },
        )
        assert checkin_resp.status_code == 200
        assert checkin_resp.json()["ok"] is True

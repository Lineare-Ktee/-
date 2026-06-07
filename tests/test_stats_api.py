"""训练统计看板 API 测试。"""
from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client():
    return TestClient(create_app())


class TestTrainingStats:
    def test_stats_returns_zeros_for_new_user(self, client):
        """新用户 → 全零统计。"""
        uid = str(uuid.uuid4())
        resp = client.get(f"/api/v1/stats/{uid}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["weekly"]["total_workouts"] == 0
        assert data["weekly"]["total_exercises"] == 0
        assert data["streak"]["current_streak"] == 0
        assert data["total_records_all_time"] == 0

    def test_stats_reflects_checkins(self, client):
        """打卡后 → 统计数据更新。"""
        uid = str(uuid.uuid4())
        for _ in range(3):
            client.post(
                "/api/v1/workouts/checkin",
                json={
                    "user_id": uid,
                    "completed_items": [{"exercise_name": "哑铃卧推", "sets": 3, "reps": 10}],
                    "perceived_effort": 7,
                },
            )
        resp = client.get(f"/api/v1/stats/{uid}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["weekly"]["total_exercises"] >= 3
        assert data["total_records_all_time"] >= 3

    def test_stats_muscle_distribution(self, client):
        """打卡不同动作 → 肌群分布正确。"""
        uid = str(uuid.uuid4())
        client.post(
            "/api/v1/workouts/checkin",
            json={
                "user_id": uid,
                "completed_items": [{"exercise_name": "哑铃卧推", "sets": 3, "reps": 10}],
                "perceived_effort": 6,
            },
        )
        client.post(
            "/api/v1/workouts/checkin",
            json={
                "user_id": uid,
                "completed_items": [{"exercise_name": "徒手深蹲", "sets": 3, "reps": 10}],
                "perceived_effort": 7,
            },
        )
        resp = client.get(f"/api/v1/stats/{uid}")
        assert resp.status_code == 200
        data = resp.json()
        groups = {g["group"] for g in data["weekly"]["muscle_group_distribution"]}
        assert "chest" in groups
        assert "legs" in groups

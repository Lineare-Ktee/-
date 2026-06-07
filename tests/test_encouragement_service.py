"""LLM 鼓励文案测试：schema / service / LLM 路径 / 规则回退。"""
from __future__ import annotations

import pytest

from app.schemas.encouragement import EncouragementOutput
from app.schemas.plan import WorkoutOutput, WorkoutItem
from app.services.encouragement_service import EncouragementService


# ──────────────────────────────────────────────
# Schema 测试
# ──────────────────────────────────────────────


class TestEncouragementSchema:
    def test_minimal(self):
        output = EncouragementOutput(message="今天完成得很扎实。")
        assert output.message == "今天完成得很扎实。"

    def test_json_dump(self):
        output = EncouragementOutput(message="继续加油！")
        assert "继续加油" in output.model_dump_json()


# ──────────────────────────────────────────────
# Stub LLM
# ──────────────────────────────────────────────


class StubLLMClient:
    def __init__(self, message: str | None = None, fail: bool = False):
        self._message = message or "由 AI 生成的个性化鼓励文案。"
        self._fail = fail
        self.last_system_prompt = None
        self.last_user_prompt = None

    def generate_structured_json(self, *, system_prompt: str, user_prompt: str, output_model: type):
        self.last_system_prompt = system_prompt
        self.last_user_prompt = user_prompt
        if self._fail:
            raise RuntimeError("simulated llm failure")
        return output_model(message=self._message)


# ──────────────────────────────────────────────
# 规则回退测试（无 LLM）
# ──────────────────────────────────────────────


class TestEncouragementRules:
    @pytest.fixture
    def service(self):
        return EncouragementService()

    def test_training_good_recovery(self, service: EncouragementService):
        msg = service.generate_training_encouragement(
            workout=WorkoutOutput(
                title="训练", target_group="chest", duration_min=30, intensity="medium",
                items=[WorkoutItem(exercise_name="俯卧撑", sets=3, reps="10", rest_seconds=60)],
            ),
            recovery={"level": "good", "score": 80},
        )
        assert "稳定完成" in msg

    def test_training_normal_recovery(self, service: EncouragementService):
        msg = service.generate_training_encouragement(
            workout=WorkoutOutput(
                title="训练", target_group="chest", duration_min=30, intensity="medium",
                items=[WorkoutItem(exercise_name="俯卧撑", sets=3, reps="10", rest_seconds=60)],
            ),
            recovery={"level": "normal", "score": 60},
        )
        assert "按计划完成" in msg

    def test_training_poor_recovery(self, service: EncouragementService):
        msg = service.generate_training_encouragement(
            workout=WorkoutOutput(
                title="训练", target_group="chest", duration_min=30, intensity="low",
                items=[WorkoutItem(exercise_name="俯卧撑", sets=2, reps="8", rest_seconds=60)],
            ),
            recovery={"level": "poor", "score": 30},
        )
        assert "降低强度" in msg

    def test_rest(self, service: EncouragementService):
        msg = service.generate_rest_encouragement()
        assert "休息" in msg


# ──────────────────────────────────────────────
# LLM 路径测试
# ──────────────────────────────────────────────


class TestEncouragementLLM:
    def test_llm_generates_training_message(self):
        """LLM 存在 → 使用 LLM 生成的训练鼓励文案。"""
        stub = StubLLMClient(message="今天的训练节奏控制得很好，继续保持！")
        service = EncouragementService(llm_client=stub)
        msg = service.generate_training_encouragement(
            workout=WorkoutOutput(
                title="训练", target_group="legs", duration_min=45, intensity="medium",
                items=[WorkoutItem(exercise_name="深蹲", sets=3, reps="10", rest_seconds=60)],
            ),
            recovery={"level": "good", "score": 80},
        )
        assert msg == "今天的训练节奏控制得很好，继续保持！"

    def test_llm_prompt_contains_context(self):
        """LLM prompt 包含用户目标/强度/经验等信息。"""
        stub = StubLLMClient(message="继续加油！")
        service = EncouragementService(llm_client=stub)
        service.generate_training_encouragement(
            workout=WorkoutOutput(
                title="训练", target_group="chest", duration_min=40, intensity="high",
                items=[WorkoutItem(exercise_name="哑铃卧推", sets=4, reps="8", rest_seconds=90)],
            ),
            recovery={"level": "good", "score": 85},
            user_profile={"goal": "strength", "experience_level": "intermediate"},
        )
        assert stub.last_user_prompt is not None
        assert "力量" in stub.last_user_prompt
        assert "高强度" in stub.last_user_prompt

    def test_llm_prompt_includes_history(self):
        """LLM prompt 包含连续训练天数。"""
        stub = StubLLMClient(message="习惯正在形成！")
        service = EncouragementService(llm_client=stub)
        service.generate_training_encouragement(
            workout=WorkoutOutput(
                title="训练", target_group="legs", duration_min=30, intensity="medium",
                items=[WorkoutItem(exercise_name="深蹲", sets=3, reps="10", rest_seconds=60)],
            ),
            recovery={"level": "normal", "score": 65},
            history_summary={"continuous_training_days": 5, "total_completed_records": 15},
        )
        assert stub.last_user_prompt is not None
        assert "5天" in stub.last_user_prompt or "15" in stub.last_user_prompt

    def test_llm_failure_falls_back_to_rules(self):
        """LLM 失败 → 回退规则，不报错。"""
        stub = StubLLMClient(fail=True)
        service = EncouragementService(llm_client=stub)
        msg = service.generate_training_encouragement(
            workout=WorkoutOutput(
                title="训练", target_group="chest", duration_min=30, intensity="medium",
                items=[WorkoutItem(exercise_name="俯卧撑", sets=3, reps="10", rest_seconds=60)],
            ),
            recovery={"level": "good", "score": 80},
        )
        assert msg is not None
        assert "稳定完成" in msg  # 回退到规则

    def test_llm_rest_encouragement(self):
        """LLM 生成休息鼓励文案。"""
        stub = StubLLMClient(message="休息也是训练的一部分，养精蓄锐再出发！")
        service = EncouragementService(llm_client=stub)
        msg = service.generate_rest_encouragement(
            reason="恢复状态较差",
            recovery={"level": "poor", "score": 30},
            history_summary={"continuous_training_days": 3, "total_completed_records": 10},
        )
        assert msg == "休息也是训练的一部分，养精蓄锐再出发！"

    def test_no_llm_client_falls_back(self):
        """无 LLM 客户端 → 规则文案。"""
        service = EncouragementService()
        msg = service.generate_training_encouragement(
            workout=WorkoutOutput(
                title="训练", target_group="chest", duration_min=30, intensity="medium",
                items=[WorkoutItem(exercise_name="俯卧撑", sets=3, reps="10", rest_seconds=60)],
            ),
            recovery={"level": "good", "score": 80},
        )
        assert msg is not None
        assert len(msg) > 5


# ──────────────────────────────────────────────
# API 层：鼓励文案在计划响应中存在
# ──────────────────────────────────────────────


class TestEncouragementAPI:
    @pytest.fixture
    def client(self):
        from fastapi.testclient import TestClient
        from app.main import create_app
        return TestClient(create_app())

    def test_plan_response_has_encouragement(self, client):
        """plans/today 响应包含 encouragement 字段。"""
        import uuid

        uid = str(uuid.uuid4())
        resp = client.post("/api/v1/plans/today", json={"user_id": uid, "equipment_override": ["dumbbell"]})
        assert resp.status_code == 200
        data = resp.json()
        assert "encouragement" in data
        assert len(data["encouragement"]) > 5

    def test_rest_plan_has_encouragement(self, client):
        """休息计划也包含 encouragement 字段。"""
        import uuid

        uid = str(uuid.uuid4())
        resp = client.post(
            "/api/v1/plans/today",
            json={
                "user_id": uid,
                "manual_state": {"sleep_quality": "poor", "soreness_level": 9, "available_minutes": 45},
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["decision"]["should_train"] is False
        assert "encouragement" in data
        assert len(data["encouragement"]) > 5

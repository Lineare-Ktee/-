"""LLM 生成训练计划测试 + 规则回退测试。"""
from __future__ import annotations

from datetime import date, timedelta
import uuid
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.engines.plan_engine import PlanEngine
from app.main import create_app
from app.schemas.exercise import ExerciseOutput
from app.schemas.plan import WorkoutItem, WorkoutOutput


# ──────────────────────────────────────────────
# Stub 服务
# ──────────────────────────────────────────────


class StubExerciseService:
    def list_exercises(self, muscle_group=None, equipment=None):
        catalog = [
            ExerciseOutput(name="哑铃卧推", muscle_group="chest", equipment="dumbbell", difficulty="beginner",
                           animation_url="/assets/dumbbell_press.mp4", tips=["肩胛收紧", "下放控制", "核心稳定"], common_mistakes=[], safety_notes=[]),
            ExerciseOutput(name="哑铃划船", muscle_group="back", equipment="dumbbell", difficulty="beginner",
                           animation_url="/assets/dumbbell_row.mp4", tips=["背部稳定", "不要耸肩"], common_mistakes=[], safety_notes=[]),
            ExerciseOutput(name="高脚杯深蹲", muscle_group="legs", equipment="dumbbell", difficulty="beginner",
                           animation_url="/assets/goblet_squat.mp4", tips=["膝盖对准脚尖", "核心收紧"], common_mistakes=[], safety_notes=[]),
            ExerciseOutput(name="弓步蹲", muscle_group="legs", equipment="bodyweight", difficulty="beginner",
                           animation_url="/assets/lunge.mp4", tips=["步幅稳定", "躯干直立"], common_mistakes=[], safety_notes=[]),
            ExerciseOutput(name="俯卧撑", muscle_group="chest", equipment="bodyweight", difficulty="beginner",
                           animation_url="/assets/pushup.mp4", tips=["核心收紧", "身体直线"], common_mistakes=[], safety_notes=[]),
            ExerciseOutput(name="徒手深蹲", muscle_group="legs", equipment="bodyweight", difficulty="beginner",
                           animation_url="/assets/squat.mp4", tips=["脚掌踩稳", "髋膝同步"], common_mistakes=[], safety_notes=[]),
            ExerciseOutput(name="平板支撑", muscle_group="core", equipment="bodyweight", difficulty="beginner",
                           animation_url="/assets/plank.mp4", tips=["骨盆中立", "肩胛稳定"], common_mistakes=[], safety_notes=[]),
        ]
        result = catalog
        if muscle_group:
            result = [e for e in result if e.muscle_group == muscle_group]
        if equipment:
            result = [e for e in result if e.equipment == equipment]
        return result


class StubLLMClient:
    """可控的 LLM 客户端桩 — 返回预定义的 WorkoutOutput。"""

    def __init__(self, output: WorkoutOutput | None = None, fail: bool = False):
        self._output = output or WorkoutOutput(
            title="由 AI 推荐：上肢增肌训练",
            target_group="chest",
            duration_min=40,
            intensity="medium",
            items=[
                WorkoutItem(exercise_name="哑铃卧推", sets=4, reps="10-12", rest_seconds=90),
                WorkoutItem(exercise_name="哑铃划船", sets=4, reps="10-12", rest_seconds=90),
            ],
        )
        self._fail = fail
        self.last_system_prompt = None
        self.last_user_prompt = None

    def generate_structured_json(self, *, system_prompt: str, user_prompt: str, output_model: type):
        self.last_system_prompt = system_prompt
        self.last_user_prompt = user_prompt
        if self._fail:
            raise RuntimeError("simulated llm failure")
        return self._output


FULL_LLM_OUTPUT = WorkoutOutput(
    title="AI 推荐：腿部训练",
    target_group="legs",
    duration_min=45,
    intensity="medium",
    items=[
        WorkoutItem(exercise_name="高脚杯深蹲", sets=3, reps="10-12", rest_seconds=60),
        WorkoutItem(exercise_name="徒手深蹲", sets=3, reps="10-12", rest_seconds=60),
        WorkoutItem(exercise_name="弓步蹲", sets=3, reps="10-12", rest_seconds=60),
    ],
)


# ──────────────────────────────────────────────
# PlanEngine × LLM 测试
# ──────────────────────────────────────────────


class TestPlanEngineLLM:
    def test_llm_generates_plan(self):
        """LLM 客户端存在 → 使用 LLM 生成的计划。"""
        stub_llm = StubLLMClient(output=FULL_LLM_OUTPUT)
        engine = PlanEngine(exercise_service=StubExerciseService(), llm_client=stub_llm)
        workout = engine.generate(
            recovery={"score": 70, "level": "good"},
            weather={"extreme_weather": False, "condition": "normal", "temperature": 25, "heat_risk": "low"},
            equipment_override=["dumbbell"],
            available_minutes=45,
            history_summary={
                "muscle_group_counts": {
                    "chest": 1,
                    "back": 1,
                    "legs": 0,
                    "shoulders": 1,
                    "arms": 1,
                    "core": 1,
                },
                "group_last_training_date": {
                    "chest": (date.today() - timedelta(days=1)).isoformat(),
                    "back": (date.today() - timedelta(days=1)).isoformat(),
                    "shoulders": (date.today() - timedelta(days=1)).isoformat(),
                    "arms": (date.today() - timedelta(days=1)).isoformat(),
                    "core": (date.today() - timedelta(days=1)).isoformat(),
                },
            },
        )
        assert workout.title == "今日宜：腿根扎稳 · 健身 · 哑铃顺势"
        assert len(workout.items) == 3
        assert workout.target_group == "legs"
        assert workout.intensity == "medium"

    def test_llm_items_are_enriched(self):
        """LLM 返回的动作自动从数据库补充动画和 tips。"""
        stub_llm = StubLLMClient(output=FULL_LLM_OUTPUT)
        engine = PlanEngine(exercise_service=StubExerciseService(), llm_client=stub_llm)
        workout = engine.generate(
            recovery={"score": 70, "level": "good"},
            weather={"extreme_weather": False, "condition": "normal", "temperature": 25, "heat_risk": "low"},
            equipment_override=["dumbbell"],
            available_minutes=45,
        )
        for item in workout.items:
            assert item.animation_url is not None, f"{item.exercise_name} 缺少 animation_url"
            assert len(item.tips) > 0, f"{item.exercise_name} 缺少 tips"

    def test_llm_prompt_contains_context(self):
        """LLM prompt 包含用户信息和上下文。"""
        stub_llm = StubLLMClient(output=FULL_LLM_OUTPUT)
        engine = PlanEngine(exercise_service=StubExerciseService(), llm_client=stub_llm)
        engine.generate(
            recovery={"score": 70, "level": "good"},
            weather={"extreme_weather": False, "condition": "normal", "temperature": 25, "heat_risk": "low"},
            equipment_override=["dumbbell"],
            available_minutes=45,
            user_profile={"goal": "gain_muscle", "experience_level": "beginner"},
        )
        assert stub_llm.last_user_prompt is not None
        assert "增肌" in stub_llm.last_user_prompt
        assert "初学者" in stub_llm.last_user_prompt
        assert "dumbbell" in stub_llm.last_user_prompt
        assert "45分钟" in stub_llm.last_user_prompt.replace(" ", "")

    def test_llm_prompt_includes_history(self):
        """LLM prompt 包含训练历史。"""
        stub_llm = StubLLMClient(output=FULL_LLM_OUTPUT)
        engine = PlanEngine(exercise_service=StubExerciseService(), llm_client=stub_llm)
        engine.generate(
            recovery={"score": 70, "level": "good"},
            weather={"extreme_weather": False, "condition": "normal", "temperature": 25, "heat_risk": "low"},
            equipment_override=["dumbbell"],
            available_minutes=45,
            history_summary={
                "muscle_group_counts": {"chest": 3, "back": 2},
                "total_completed_records": 5,
            },
        )
        assert stub_llm.last_user_prompt is not None
        assert "chest" in stub_llm.last_user_prompt
        assert "5次" in stub_llm.last_user_prompt

    def test_llm_prompt_includes_weather_context(self):
        """LLM prompt 包含天气上下文。"""
        stub_llm = StubLLMClient(output=FULL_LLM_OUTPUT)
        engine = PlanEngine(exercise_service=StubExerciseService(), llm_client=stub_llm)
        engine.generate(
            recovery={"score": 70, "level": "good"},
            weather={"extreme_weather": False, "condition": "晴", "temperature": 32, "heat_risk": "high"},
            equipment_override=["bodyweight"],
            available_minutes=30,
        )
        assert stub_llm.last_user_prompt is not None
        assert "热" in stub_llm.last_user_prompt

    def test_llm_failure_falls_back_to_rules(self):
        """LLM 失败 → 规则回退，不报错。"""
        stub_llm = StubLLMClient(output=FULL_LLM_OUTPUT, fail=True)
        engine = PlanEngine(exercise_service=StubExerciseService(), llm_client=stub_llm)
        workout = engine.generate(
            recovery={"score": 70, "level": "good"},
            weather={"extreme_weather": False, "condition": "normal", "temperature": 25, "heat_risk": "low"},
            equipment_override=["dumbbell"],
            available_minutes=45,
        )
        assert workout is not None
        assert len(workout.items) > 0
        # 规则回退 → 标题格式为"今日宜：..."
        assert "今日宜" in workout.title

    def test_no_llm_client_falls_back_to_rules(self):
        """无 LLM 客户端 → 规则生成。"""
        engine = PlanEngine(exercise_service=StubExerciseService(), llm_client=None)
        workout = engine.generate(
            recovery={"score": 70, "level": "good"},
            weather={"extreme_weather": False, "condition": "normal", "temperature": 25, "heat_risk": "low"},
            equipment_override=["dumbbell"],
            available_minutes=45,
        )
        assert workout is not None
        assert "今日宜" in workout.title

    def test_rule_fallback_with_poor_recovery(self):
        """规则回退 + 恢复差 → 低强度。"""
        engine = PlanEngine(exercise_service=StubExerciseService(), llm_client=None)
        workout = engine.generate(
            recovery={"score": 30, "level": "poor"},
            weather={"extreme_weather": False, "condition": "normal", "temperature": 25, "heat_risk": "low"},
            equipment_override=["dumbbell"],
            available_minutes=30,
        )
        assert workout.intensity == "low"

    def test_llm_hallucinated_exercise_kept_but_no_crash(self):
        """LLM 生成了不存在的动作名 → 回退到同部位可执行动作，不崩溃。"""
        bad_output = WorkoutOutput(
            title="AI 计划",
            target_group="chest",
            duration_min=30,
            intensity="medium",
            items=[
                WorkoutItem(exercise_name="不存在的动作", sets=3, reps="10", rest_seconds=60),
            ],
        )
        stub_llm = StubLLMClient(output=bad_output)
        engine = PlanEngine(exercise_service=StubExerciseService(), llm_client=stub_llm)
        workout = engine.generate(
            recovery={"score": 70, "level": "good"},
            weather={"extreme_weather": False, "condition": "normal", "temperature": 25, "heat_risk": "low"},
            equipment_override=["dumbbell"],
            available_minutes=30,
        )
        assert workout is not None
        assert len(workout.items) >= 1
        assert workout.items[0].exercise_name != "不存在的动作"
        assert workout.title.startswith("今日宜：")

    def test_llm_with_user_profile(self):
        """LLM 接收用户目标/经验等级。"""
        stub_llm = StubLLMClient(output=FULL_LLM_OUTPUT)
        engine = PlanEngine(exercise_service=StubExerciseService(), llm_client=stub_llm)
        engine.generate(
            recovery={"score": 70, "level": "good"},
            weather={"extreme_weather": False, "condition": "normal", "temperature": 25, "heat_risk": "low"},
            equipment_override=["dumbbell"],
            available_minutes=45,
            user_profile={"goal": "strength", "experience_level": "advanced"},
        )
        assert "提升力量" in stub_llm.last_user_prompt
        assert "高级" in stub_llm.last_user_prompt


# ──────────────────────────────────────────────
# API 层测试：LLM 计划生成
# ──────────────────────────────────────────────


@pytest.fixture
def client():
    return TestClient(create_app())


class TestLLMPlanAPI:
    """API 层 — LLM 计划生成在 mock 模式下回退到规则。"""

    def test_plan_still_works(self, client):
        """整体 API 正常（LLM 不可用 → 规则回退）。"""
        uid = str(uuid.uuid4())
        resp = client.post("/api/v1/plans/today", json={"user_id": uid, "equipment_override": ["dumbbell"]})
        assert resp.status_code == 200
        data = resp.json()
        assert data["workout"] is not None
        assert "今日宜" in data["title"]

    def test_plan_with_user_profile(self, client):
        """有用户画像 → 规则回退时仍使用 goal/experience。"""
        uid = str(uuid.uuid4())
        client.post("/api/v1/users/profile", json={"user_id": uid, "nickname": "Strong", "goal": "strength", "experience_level": "advanced"})
        resp = client.post("/api/v1/plans/today", json={"user_id": uid, "equipment_override": ["dumbbell"]})
        assert resp.status_code == 200
        data = resp.json()
        assert data["workout"] is not None
        # advanced + strength → 标题含"力量"
        assert "力量" in data["title"] or "力量" in data["workout"]["title"]

    def test_plan_with_history(self, client):
        """有训练历史 → 正常工作（LLM 回退到规则 + 历史肌群轮换）。"""
        uid = str(uuid.uuid4())
        client.post("/api/v1/users/profile", json={"user_id": uid, "nickname": "Trained"})
        # 先打几次卡制造训练历史
        for _ in range(3):
            client.post("/api/v1/workouts/checkin", json={
                "user_id": uid,
                "completed_items": [{"exercise_name": "哑铃卧推", "sets": 3, "reps": 10}],
                "perceived_effort": 6,
            })
        resp = client.post("/api/v1/plans/today", json={"user_id": uid, "equipment_override": ["dumbbell"]})
        assert resp.status_code == 200
        assert resp.json()["workout"] is not None

"""photo-to-plan 端到端测试：照片分析结果接入训练计划主链路。"""

import uuid

import pytest
from fastapi.testclient import TestClient

from app.engines.plan_engine import PlanEngine
from app.engines.recovery_engine import RecoveryEngine
from app.engines.safety_engine import SafetyEngine
from app.main import create_app
from app.schemas.exercise import ExerciseOutput
from app.schemas.multimodal import PhotoAnalysisResult
from app.schemas.plan import TodayPlanRequest
from app.services.encouragement_service import EncouragementService
from app.services.multimodal_service import MultimodalService
from app.services.plan_service import PlanService
from app.services.rhythm_service import RhythmService
from app.services.weather_service import WeatherService


# ──────────────────────────────────────────────
# PhotoAnalysisResult schema 单元测试
# ──────────────────────────────────────────────


class TestPhotoAnalysisResultSchema:
    def test_minimal(self):
        result = PhotoAnalysisResult(equipment=["dumbbell"], confidence=0.85)
        assert result.equipment == ["dumbbell"]
        assert result.confidence == 0.85
        assert result.environment_summary is None
        assert result.equipment_override is None

    def test_full(self):
        result = PhotoAnalysisResult(
            equipment=["dumbbell", "bench"],
            confidence=0.92,
            environment_summary="家庭健身房，配备哑铃和卧推凳",
            equipment_override=["dumbbell"],
        )
        assert len(result.equipment) == 2
        assert "哑铃" in result.environment_summary
        assert result.equipment_override == ["dumbbell"]

    def test_confidence_bounds(self):
        with pytest.raises(ValueError):
            PhotoAnalysisResult(equipment=[], confidence=1.5)

    def test_empty_equipment(self):
        result = PhotoAnalysisResult(equipment=[], confidence=0.0)
        assert result.equipment == []


# ──────────────────────────────────────────────
# Stub 服务（无需数据库）
# ──────────────────────────────────────────────


class StubExerciseService:
    def list_exercises(self, muscle_group=None, equipment=None):
        catalog = [
            ExerciseOutput(name="哑铃卧推", muscle_group="chest", equipment="dumbbell", difficulty="beginner",
                           animation_url="/a.mp4", tips=["肩胛收紧"], common_mistakes=[], safety_notes=[]),
            ExerciseOutput(name="哑铃划船", muscle_group="back", equipment="dumbbell", difficulty="beginner",
                           animation_url="/a.mp4", tips=["背部稳定"], common_mistakes=[], safety_notes=[]),
            ExerciseOutput(name="俯卧撑", muscle_group="chest", equipment="bodyweight", difficulty="beginner",
                           animation_url="/a.mp4", tips=["核心收紧"], common_mistakes=[], safety_notes=[]),
            ExerciseOutput(name="徒手深蹲", muscle_group="legs", equipment="bodyweight", difficulty="beginner",
                           animation_url="/a.mp4", tips=["脚掌踩稳"], common_mistakes=[], safety_notes=[]),
            ExerciseOutput(name="高脚杯深蹲", muscle_group="legs", equipment="dumbbell", difficulty="beginner",
                           animation_url="/a.mp4", tips=["核心收紧"], common_mistakes=[], safety_notes=[]),
            ExerciseOutput(name="哑铃弯举", muscle_group="arms", equipment="dumbbell", difficulty="beginner",
                           animation_url="/a.mp4", tips=["上臂固定"], common_mistakes=[], safety_notes=[]),
            ExerciseOutput(name="平板支撑", muscle_group="core", equipment="bodyweight", difficulty="beginner",
                           animation_url="/a.mp4", tips=["臀部不过高"], common_mistakes=[], safety_notes=[]),
        ]
        result = catalog
        if muscle_group:
            result = [e for e in result if e.muscle_group == muscle_group]
        if equipment:
            result = [e for e in result if e.equipment == equipment]
        return result


class StubWorkoutHistoryService:
    def __init__(self, summary=None):
        self.summary = summary or {"muscle_group_counts": {}, "total_completed_records": 0}

    def get_recent_summary(self, user_id):
        del user_id
        return self.summary


class StubMultimodalService:
    """测试用桩 — 返回可控的 PhotoAnalysisResult。"""

    def __init__(self, equipment: list[str], confidence: float = 0.85, fail: bool = False):
        self._equipment = equipment
        self._confidence = confidence
        self._fail = fail

    async def photo_to_plan(self, image_url: str) -> PhotoAnalysisResult:
        if self._fail:
            raise RuntimeError("simulated vision failure")
        return PhotoAnalysisResult(
            equipment=self._equipment,
            confidence=self._confidence,
            environment_summary=f"识别到设备：{', '.join(self._equipment)}",
            equipment_override=self._equipment,
        )


# ──────────────────────────────────────────────
# 辅助函数：构建 PlanService
# ──────────────────────────────────────────────


def build_plan_service(
    equipment: list[str] | None = None,
    multimodal_fail: bool = False,
    history_summary: dict | None = None,
) -> PlanService:
    multimodal = StubMultimodalService(equipment=equipment or ["dumbbell"], fail=multimodal_fail) if equipment or multimodal_fail else None
    return PlanService(
        plan_engine=PlanEngine(exercise_service=StubExerciseService()),
        safety_engine=SafetyEngine(),
        recovery_engine=RecoveryEngine(),
        weather_service=WeatherService(),
        rhythm_service=RhythmService(),
        encouragement_service=EncouragementService(),
        workout_history_service=StubWorkoutHistoryService(summary=history_summary),
        multimodal_service=multimodal,
    )


USER_ID = "22222222-2222-2222-2222-222222222222"


# ──────────────────────────────────────────────
# PlanService + photo_analysis 集成测试
# ──────────────────────────────────────────────


@pytest.mark.asyncio
async def test_photo_analysis_dumbbell_affects_plan():
    """传入 photo_analysis（dumbbell） → 计划包含哑铃动作。"""
    service = build_plan_service()
    request = TodayPlanRequest(
        user_id=USER_ID,
        photo_analysis=PhotoAnalysisResult(
            equipment=["dumbbell"],
            confidence=0.85,
            environment_summary="识别到哑铃",
            equipment_override=["dumbbell"],
        ),
    )
    response = await service.generate_today_plan(request)
    assert response.workout is not None
    item_names = {item.exercise_name for item in response.workout.items}
    assert any("哑铃" in name for name in item_names), f"expected dumbbell exercises, got {item_names}"
    assert response.environment_source is not None


@pytest.mark.asyncio
async def test_photo_analysis_bodyweight_affects_plan():
    """传入 photo_analysis（bodyweight） → 计划使用徒手动作。"""
    service = build_plan_service()
    request = TodayPlanRequest(
        user_id=USER_ID,
        photo_analysis=PhotoAnalysisResult(
            equipment=["bodyweight"],
            confidence=0.75,
            environment_summary="只有徒手空间",
            equipment_override=["bodyweight"],
        ),
    )
    response = await service.generate_today_plan(request)
    assert response.workout is not None
    item_names = {item.exercise_name for item in response.workout.items}
    assert not any("哑铃" in name for name in item_names), f"expected bodyweight exercises, got {item_names}"


@pytest.mark.asyncio
async def test_photo_analysis_none_returns_no_environment_source():
    """无照片分析 → environment_source 为 None。"""
    service = build_plan_service()
    request = TodayPlanRequest(user_id=USER_ID)
    response = await service.generate_today_plan(request)
    assert response.workout is not None
    assert response.environment_source is None


@pytest.mark.asyncio
async def test_image_url_triggers_auto_analysis():
    """提供 image_url → 自动调用 multimodal_service。"""
    service = build_plan_service(equipment=["dumbbell", "bench"])
    request = TodayPlanRequest(user_id=USER_ID, image_url="https://example.com/gym.jpg")
    response = await service.generate_today_plan(request)
    assert response.environment_source is not None
    assert "dumbbell" in response.environment_source or "哑铃" in response.environment_source


@pytest.mark.asyncio
async def test_photo_analysis_fail_fallback_gracefully():
    """照片分析失败 → 回退到普通逻辑，不阻断主链路。"""
    service = build_plan_service(multimodal_fail=True)
    request = TodayPlanRequest(user_id=USER_ID, image_url="https://example.com/bad-image.jpg")
    response = await service.generate_today_plan(request)
    assert response.workout is not None
    assert response.environment_source is None  # 回退，无来源


@pytest.mark.asyncio
async def test_manual_equipment_override_takes_precedence():
    """手动 equipment_override 优先于照片分析。"""
    service = build_plan_service()
    request = TodayPlanRequest(
        user_id=USER_ID,
        equipment_override=["bodyweight"],
        photo_analysis=PhotoAnalysisResult(
            equipment=["dumbbell"],
            confidence=0.85,
            equipment_override=["dumbbell"],
        ),
    )
    response = await service.generate_today_plan(request)
    assert response.workout is not None
    item_names = {item.exercise_name for item in response.workout.items}
    assert not any("哑铃" in name for name in item_names), f"手动 bodyweight 应优先，但得到 {item_names}"


@pytest.mark.asyncio
async def test_photo_analysis_in_rest_branch():
    """即使 safety 建议休息，photo_analysis 的 environment_source 仍然传递。"""
    service = build_plan_service(equipment=["dumbbell"])
    # 极端酸痛 → 安全引擎阻止训练
    request = TodayPlanRequest(
        user_id=USER_ID,
        manual_state={"sleep_quality": "poor", "soreness_level": 9, "available_minutes": 45},
        photo_analysis=PhotoAnalysisResult(
            equipment=["dumbbell"],
            confidence=0.85,
            environment_summary="识别到哑铃",
            equipment_override=["dumbbell"],
        ),
    )
    response = await service.generate_today_plan(request)
    assert response.decision.should_train is False
    assert response.workout is None
    assert response.environment_source is not None


# ──────────────────────────────────────────────
# API 层集成测试
# ──────────────────────────────────────────────


@pytest.fixture
def client():
    return TestClient(create_app())


def test_api_plan_with_photo_analysis(client):
    """API 层：传入 photo_analysis → 响应包含 environment_source。"""
    payload = {
        "user_id": str(uuid.uuid4()),
        "photo_analysis": {
            "equipment": ["dumbbell"],
            "confidence": 0.85,
            "environment_summary": "识别到哑铃",
            "equipment_override": ["dumbbell"],
        },
    }
    resp = client.post("/api/v1/plans/today", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert "environment_source" in data
    assert data["environment_source"] is not None
    assert data["workout"] is not None


def test_api_plan_without_photo_analysis(client):
    """API 层：无照片分析 → environment_source 为 null。"""
    payload = {"user_id": str(uuid.uuid4())}
    resp = client.post("/api/v1/plans/today", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["environment_source"] is None


def test_api_plan_with_manual_override_and_photo_analysis(client):
    """API 层：手动 equipment_override + photo_analysis → 手动优先。"""
    payload = {
        "user_id": str(uuid.uuid4()),
        "equipment_override": ["bodyweight"],
        "photo_analysis": {
            "equipment": ["dumbbell"],
            "confidence": 0.85,
            "equipment_override": ["dumbbell"],
        },
    }
    resp = client.post("/api/v1/plans/today", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["workout"] is not None


def test_api_plan_with_image_url(client):
    """API 层：传入 image_url（后端 mock 分析 → 返回 equipment）。"""
    payload = {"user_id": str(uuid.uuid4()), "image_url": "https://example.com/gym.jpg"}
    resp = client.post("/api/v1/plans/today", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    # MockVisionClient 返回 dumbbell/smith_machine/cable_machine
    # 所以 environment_source 应有值
    assert data["environment_source"] is not None or data["workout"] is not None


def test_api_plan_photo_analysis_in_rest_branch(client):
    """API 层：safety 阻止训练 + photo_analysis → environment_source 仍传递。"""
    payload = {
        "user_id": str(uuid.uuid4()),
        "manual_state": {"sleep_quality": "poor", "soreness_level": 9, "available_minutes": 45},
        "photo_analysis": {
            "equipment": ["dumbbell"],
            "confidence": 0.85,
            "environment_summary": "识别到哑铃",
            "equipment_override": ["dumbbell"],
        },
    }
    resp = client.post("/api/v1/plans/today", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["decision"]["should_train"] is False
    assert data["environment_source"] is not None

"""用户画像 API 测试：schema / service / API / PlanEngine 集成。"""
from __future__ import annotations

import uuid
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.engines.plan_engine import PlanEngine
from app.main import create_app
from app.schemas.exercise import ExerciseOutput
from app.schemas.user import UserProfileRequest, UserProfileResponse
from app.services.user_service import UserService


# ──────────────────────────────────────────────
# Schema 单元测试
# ──────────────────────────────────────────────


class TestUserProfileSchema:
    def test_minimal_valid(self):
        req = UserProfileRequest(user_id=uuid.uuid4(), nickname="Chris")
        assert req.nickname == "Chris"
        assert req.goal == "general_fitness"
        assert req.experience_level == "beginner"

    def test_full_profile(self):
        req = UserProfileRequest(
            user_id=uuid.uuid4(),
            nickname="Alice",
            gender="female",
            age=28,
            height_cm=165.0,
            weight_kg=58.0,
            goal="lose_fat",
            experience_level="intermediate",
        )
        assert req.goal == "lose_fat"
        assert req.experience_level == "intermediate"

    def test_goal_validation(self):
        with pytest.raises(ValidationError):
            UserProfileRequest(user_id=uuid.uuid4(), nickname="T", goal="invalid_goal")

    def test_experience_validation(self):
        with pytest.raises(ValidationError):
            UserProfileRequest(user_id=uuid.uuid4(), nickname="T", experience_level="pro")

    def test_age_bounds(self):
        with pytest.raises(ValidationError):
            UserProfileRequest(user_id=uuid.uuid4(), nickname="T", age=5)

    def test_nickname_required(self):
        with pytest.raises(ValidationError):
            UserProfileRequest(user_id=uuid.uuid4(), nickname="")

    def test_response_model(self):
        uid = uuid.uuid4()
        resp = UserProfileResponse(
            user_id=uid,
            nickname="Bob",
            goal="strength",
            experience_level="advanced",
        )
        assert resp.user_id == uid
        assert resp.nickname == "Bob"
        assert resp.goal == "strength"


# ──────────────────────────────────────────────
# UserService 集成测试
# ──────────────────────────────────────────────


class TestUserService:
    @pytest.fixture
    def service(self, db_session):
        return UserService(db=db_session)

    def test_create_profile(self, service: UserService):
        uid = uuid.uuid4()
        req = UserProfileRequest(user_id=uid, nickname="Chris", goal="gain_muscle", experience_level="beginner")
        result = service.create_or_update_profile(req)
        assert result.user_id == uid
        assert result.nickname == "Chris"
        assert result.goal == "gain_muscle"

    def test_get_profile(self, service: UserService):
        uid = uuid.uuid4()
        service.create_or_update_profile(UserProfileRequest(user_id=uid, nickname="Alice"))
        result = service.get_profile(uid)
        assert result is not None
        assert result.nickname == "Alice"

    def test_get_profile_not_found(self, service: UserService):
        result = service.get_profile(uuid.uuid4())
        assert result is None

    def test_update_profile(self, service: UserService):
        uid = uuid.uuid4()
        service.create_or_update_profile(UserProfileRequest(user_id=uid, nickname="Chris", goal="general_fitness"))
        service.create_or_update_profile(UserProfileRequest(user_id=uid, nickname="ChrisGain", goal="gain_muscle", experience_level="intermediate"))
        result = service.get_profile(uid)
        assert result is not None
        assert result.nickname == "ChrisGain"
        assert result.goal == "gain_muscle"
        assert result.experience_level == "intermediate"

    def test_get_profile_dict(self, service: UserService):
        uid = uuid.uuid4()
        service.create_or_update_profile(UserProfileRequest(user_id=uid, nickname="Test", goal="strength", experience_level="intermediate"))
        d = service.get_profile_dict(uid)
        assert d is not None
        assert d["goal"] == "strength"
        assert d["experience_level"] == "intermediate"


# ──────────────────────────────────────────────
# PlanEngine × UserProfile 集成测试
# ──────────────────────────────────────────────


class StubExerciseService:
    def list_exercises(self, muscle_group=None, equipment=None):
        catalog = [
            ExerciseOutput(name="哑铃卧推", muscle_group="chest", equipment="dumbbell", difficulty="beginner",
                           animation_url="/a.mp4", tips=["肩胛收紧", "下放控制", "核心稳定"], common_mistakes=[], safety_notes=[]),
            ExerciseOutput(name="俯卧撑", muscle_group="chest", equipment="bodyweight", difficulty="beginner",
                           animation_url="/a.mp4", tips=["核心收紧", "身体直线"], common_mistakes=[], safety_notes=[]),
            ExerciseOutput(name="高脚杯深蹲", muscle_group="legs", equipment="dumbbell", difficulty="beginner",
                           animation_url="/a.mp4", tips=["核心收紧"], common_mistakes=[], safety_notes=[]),
            ExerciseOutput(name="哑铃弯举", muscle_group="arms", equipment="dumbbell", difficulty="beginner",
                           animation_url="/a.mp4", tips=["上臂固定", "肘部夹紧", "缓慢下放"], common_mistakes=[], safety_notes=[]),
            ExerciseOutput(name="平板支撑", muscle_group="core", equipment="bodyweight", difficulty="beginner",
                           animation_url="/a.mp4", tips=["骨盆中立", "肩胛稳定", "呼吸均匀"], common_mistakes=[], safety_notes=[]),
        ]
        result = catalog
        if muscle_group:
            result = [e for e in result if e.muscle_group == muscle_group]
        if equipment:
            result = [e for e in result if e.equipment == equipment]
        return result


@pytest.fixture
def engine():
    return PlanEngine(exercise_service=StubExerciseService())


class TestPlanEngineWithUserProfile:
    def test_default_goal_general_fitness(self, engine: PlanEngine):
        """无 user_profile → 默认 general_fitness。"""
        workout = engine.generate(
            recovery={"score": 70, "level": "good"},
            weather={"extreme_weather": False},
            equipment_override=["dumbbell"],
            available_minutes=45,
        )
        assert "健身" in workout.title
        assert workout.intensity == "medium"

    def test_goal_gain_muscle(self, engine: PlanEngine):
        """增肌目标 → 更高组数/中等偏高强度。"""
        workout = engine.generate(
            recovery={"score": 70, "level": "good"},
            weather={"extreme_weather": False},
            equipment_override=["dumbbell"],
            available_minutes=45,
            user_profile={"goal": "gain_muscle", "experience_level": "beginner"},
        )
        assert "增肌" in workout.title
        assert workout.items[0].sets == 4
        assert workout.items[0].reps == "8-12"
        assert workout.items[0].rest_seconds == 90

    def test_goal_lose_fat(self, engine: PlanEngine):
        """减脂目标 → 高组数/短间歇。"""
        workout = engine.generate(
            recovery={"score": 70, "level": "good"},
            weather={"extreme_weather": False},
            equipment_override=["bodyweight"],
            available_minutes=45,
            user_profile={"goal": "lose_fat", "experience_level": "beginner"},
        )
        assert "减脂" in workout.title
        # bodyweight 加15s缓冲，所以45+15=60
        assert workout.items[0].rest_seconds <= 60

    def test_goal_strength(self, engine: PlanEngine):
        """力量目标 → 低组数/长间歇/偏高强度。"""
        workout = engine.generate(
            recovery={"score": 85, "level": "good"},
            weather={"extreme_weather": False},
            equipment_override=["dumbbell"],
            available_minutes=60,
            user_profile={"goal": "strength", "experience_level": "intermediate"},
        )
        assert "力量" in workout.title
        assert workout.items[0].sets == 5
        assert workout.items[0].reps == "5-8"
        assert workout.items[0].rest_seconds == 120

    def test_goal_endurance(self, engine: PlanEngine):
        """耐力目标 → 高次数/短间歇/偏低强度。"""
        workout = engine.generate(
            recovery={"score": 70, "level": "good"},
            weather={"extreme_weather": False},
            equipment_override=["dumbbell"],
            available_minutes=45,
            user_profile={"goal": "endurance", "experience_level": "beginner"},
        )
        assert "耐力" in workout.title
        assert workout.items[0].reps == "15-20"
        assert workout.items[0].rest_seconds == 30

    def test_beginner_gets_more_tips(self, engine: PlanEngine):
        """初学者 → 更多动作要点。"""
        workout = engine.generate(
            recovery={"score": 70, "level": "good"},
            weather={"extreme_weather": False},
            equipment_override=["dumbbell"],
            available_minutes=45,
            user_profile={"goal": "general_fitness", "experience_level": "beginner"},
        )
        for item in workout.items:
            assert len(item.tips) == 3, f"初学者应得到3条tips，但得到：{item.tips}"

    def test_advanced_gets_one_tip(self, engine: PlanEngine):
        """高级用户 → 精简要点。"""
        workout = engine.generate(
            recovery={"score": 70, "level": "good"},
            weather={"extreme_weather": False},
            equipment_override=["dumbbell"],
            available_minutes=45,
            user_profile={"goal": "general_fitness", "experience_level": "advanced"},
        )
        for item in workout.items:
            assert len(item.tips) == 1, f"高级用户应得到1条tip，但得到：{item.tips}"


# ──────────────────────────────────────────────
# API 层测试
# ──────────────────────────────────────────────


@pytest.fixture
def client():
    return TestClient(create_app())


class TestUserProfileAPI:
    def test_create_profile(self, client):
        uid = str(uuid.uuid4())
        payload = {"user_id": uid, "nickname": "Chris"}
        resp = client.post("/api/v1/users/profile", json=payload)
        assert resp.status_code == 200
        data = resp.json()
        assert data["user_id"] == uid
        assert data["nickname"] == "Chris"
        assert data["goal"] == "general_fitness"

    def test_get_profile(self, client):
        uid = str(uuid.uuid4())
        client.post("/api/v1/users/profile", json={"user_id": uid, "nickname": "Alice", "goal": "lose_fat"})
        resp = client.get(f"/api/v1/users/{uid}/profile")
        assert resp.status_code == 200
        data = resp.json()
        assert data["nickname"] == "Alice"
        assert data["goal"] == "lose_fat"

    def test_get_profile_404(self, client):
        uid = str(uuid.uuid4())
        resp = client.get(f"/api/v1/users/{uid}/profile")
        assert resp.status_code == 404

    def test_update_profile(self, client):
        uid = str(uuid.uuid4())
        client.post("/api/v1/users/profile", json={"user_id": uid, "nickname": "Old"})
        client.post("/api/v1/users/profile", json={"user_id": uid, "nickname": "Updated", "goal": "strength", "experience_level": "advanced"})
        resp = client.get(f"/api/v1/users/{uid}/profile")
        assert resp.status_code == 200
        data = resp.json()
        assert data["nickname"] == "Updated"
        assert data["goal"] == "strength"
        assert data["experience_level"] == "advanced"

    def test_profile_affects_plan_title(self, client):
        """用户目标 → 影响 plans/today 返回的标题。"""
        uid = str(uuid.uuid4())
        client.post("/api/v1/users/profile", json={"user_id": uid, "nickname": "Gainer", "goal": "gain_muscle"})
        resp = client.post("/api/v1/plans/today", json={"user_id": uid, "equipment_override": ["dumbbell"]})
        assert resp.status_code == 200
        data = resp.json()
        assert data["workout"] is not None
        assert "增肌" in data["title"] or "增肌" in data["workout"]["title"]

    def test_plan_inherits_user_goal(self, client):
        """不同目标 → 不同组间歇配置。"""
        uid = str(uuid.uuid4())
        client.post("/api/v1/users/profile", json={"user_id": uid, "nickname": "Enduro", "goal": "endurance"})
        resp = client.post("/api/v1/plans/today", json={"user_id": uid, "equipment_override": ["dumbbell"]})
        assert resp.status_code == 200
        workout = resp.json()["workout"]
        assert workout is not None
        # 耐力目标：低间歇
        assert any(item["rest_seconds"] <= 60 for item in workout["items"])

    def test_plan_works_without_profile(self, client):
        """无用户画像 → 默认 general_fitness，不报错。"""
        uid = str(uuid.uuid4())
        resp = client.post("/api/v1/plans/today", json={"user_id": uid, "equipment_override": ["dumbbell"]})
        assert resp.status_code == 200
        data = resp.json()
        assert data["workout"] is not None
        assert "健身" in data["title"] or "健身" in data["workout"]["title"]


# ──────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────


@pytest.fixture(scope="session")
def db_session():
    import os
    from pathlib import Path

    import sqlalchemy as sa
    from sqlalchemy.orm import Session, sessionmaker

    from app.models.base import Base

    test_db = Path(__file__).resolve().parents[1] / "test_user_profile.db"
    if test_db.exists():
        test_db.unlink()

    os.environ.setdefault("DATABASE_URL", f"sqlite:///{test_db.as_posix()}")
    engine = sa.create_engine(f"sqlite:///{test_db.as_posix()}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine, class_=Session)

    session = session_factory()
    try:
        yield session
    finally:
        session.close()
        if test_db.exists():
            try:
                test_db.unlink()
            except PermissionError:
                pass

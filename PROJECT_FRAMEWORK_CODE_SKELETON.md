# GymAI Coach 系统设计与代码骨架 V2.1

> 交给 Codex / AI Coding Agent 使用的工程设计文档。  
> 本文档目标：先生成一个可运行的模块化单体后端，再逐步接入 LLM、多模态识别、天气服务和动作动画库。

---

## 0. 项目一句话定位

GymAI Coach 是一个以 **今日训练建议** 为核心的 AI 健身陪伴系统。

它结合：

- 用户目标
- 训练历史
- 恢复状态
- 天气现实因素
- 节律/黄历解释层
- 可选多模态能力

每天给用户生成：

```text
今天练不练
今天练什么
今天不练什么
为什么这么安排
如何安全完成
训练后如何鼓励用户坚持
```

核心公式：

```text
现实决定能不能练
科学决定练什么
节律决定如何解释
AI负责陪用户坚持
```

---

## 1. 产品边界

### 1.1 必须遵守

系统可以提供：

- 一般健身建议
- 训练计划
- 动作教学
- 训练鼓励
- 天气/恢复相关提醒
- 娱乐性/解释性的节律分析

系统不能提供：

- 医疗诊断
- 康复治疗方案
- 疾病判断
- 极端减脂建议
- 保证性身材承诺
- 替代医生或真人私教的声明

统一安全提示：

```text
本应用仅提供一般健身建议，不能替代医生、康复师或专业私教。
如存在伤病、慢性疾病、胸闷、头晕、剧烈疼痛等情况，请停止训练并咨询专业人士。
```

---

## 2. 核心产品原则

### 2.1 不强制拍照

以下功能全部是可选增强：

- 自拍身材分析
- 健身房器械识别
- 动作规范检测

用户即使不拍照，也必须能完成主流程：

```text
打开应用
↓
生成今日训练建议
↓
查看动作动画
↓
完成训练打卡
↓
获得鼓励反馈
```

---

### 2.2 不维护复杂 Gym Profile

不做自动场馆档案维护。

用户只有在需要时主动选择：

```text
识别当前健身房器械
```

识别结果只用于：

```text
优化本次训练计划
```

不强制长期保存。

---

### 2.3 节律不是随机抽签

节律/黄历层不能是纯随机。

它应该基于：

- 日期
- 天气
- 恢复状态
- 训练历史
- 用户目标

生成看起来有“专业解释感”的建议。

但底层仍然由训练科学和安全规则主导。

---

## 3. 推荐技术路线

### 3.1 后端

推荐：

```text
Python 3.11+
FastAPI
Pydantic v2
SQLAlchemy 2.x
PostgreSQL
Redis
Alembic
```

原因：

- FastAPI 适合基于 Python 类型提示快速构建 API，并自带 OpenAPI 文档能力。
- Pydantic 适合请求/响应数据校验。
- SQLAlchemy 是成熟的 Python ORM/SQL 工具包。
- Redis 用于缓存天气、临时会话、任务状态。

参考：
- FastAPI 官方文档：FastAPI 是基于标准 Python 类型提示构建 API 的高性能 Web 框架。
- Pydantic 官方文档：Pydantic 使用 Python 类型进行数据校验。
- SQLAlchemy 官方文档：SQLAlchemy 是 Python SQL toolkit 和 ORM。

---

### 3.2 前端

V1 推荐：

```text
微信小程序
```

V2 可选：

```text
React Native / Expo
```

原因：

- V1 先验证产品闭环。
- 微信小程序更适合快速上线、拍照、打卡、分享。
- React Native 后续适合跨端 App。

---

### 3.3 AI 能力

V1 先使用抽象接口，允许后续替换模型。

```text
LLMClient
VisionClient
WeatherClient
```

不要在业务代码里直接写死某个模型厂商。

---

## 4. 总体架构

采用模块化单体：

```text
client
  ↓
FastAPI Backend
  ↓
Application Services
  ↓
Domain Engines
  ↓
Infrastructure Adapters
  ↓
Database / Redis / External APIs / Object Storage
```

---

## 5. 推荐目录结构

```text
gymai-coach/
├── README.md
├── PROJECT_FRAMEWORK.md
├── pyproject.toml
├── .env.example
├── docker-compose.yml
├── alembic.ini
├── alembic/
│   └── versions/
├── app/
│   ├── main.py
│   ├── core/
│   │   ├── config.py
│   │   ├── security.py
│   │   ├── logging.py
│   │   └── exceptions.py
│   ├── api/
│   │   ├── deps.py
│   │   └── v1/
│   │       ├── router.py
│   │       ├── auth.py
│   │       ├── users.py
│   │       ├── plans.py
│   │       ├── workouts.py
│   │       ├── exercises.py
│   │       ├── rhythm.py
│   │       ├── weather.py
│   │       └── multimodal.py
│   ├── schemas/
│   │   ├── user.py
│   │   ├── workout.py
│   │   ├── plan.py
│   │   ├── exercise.py
│   │   ├── rhythm.py
│   │   ├── weather.py
│   │   └── multimodal.py
│   ├── models/
│   │   ├── base.py
│   │   ├── user.py
│   │   ├── workout.py
│   │   ├── exercise.py
│   │   └── generated_asset.py
│   ├── services/
│   │   ├── user_service.py
│   │   ├── workout_service.py
│   │   ├── plan_service.py
│   │   ├── exercise_service.py
│   │   ├── rhythm_service.py
│   │   ├── weather_service.py
│   │   ├── encouragement_service.py
│   │   └── multimodal_service.py
│   ├── engines/
│   │   ├── plan_engine.py
│   │   ├── rhythm_engine.py
│   │   ├── safety_engine.py
│   │   ├── recovery_engine.py
│   │   └── equipment_engine.py
│   ├── integrations/
│   │   ├── llm_client.py
│   │   ├── vision_client.py
│   │   ├── weather_client.py
│   │   ├── object_storage.py
│   │   └── cache.py
│   ├── db/
│   │   ├── session.py
│   │   └── seed.py
│   └── prompts/
│       ├── plan_prompt.md
│       ├── rhythm_prompt.md
│       ├── encouragement_prompt.md
│       └── safety_rules.md
└── tests/
    ├── test_plan_engine.py
    ├── test_rhythm_engine.py
    ├── test_safety_engine.py
    └── test_api_plans.py
```

---

## 6. 核心业务流程

### 6.1 今日训练建议

```text
用户请求今日建议
↓
读取用户画像
↓
读取最近训练记录
↓
获取天气
↓
计算恢复状态
↓
安全规则判断
↓
生成训练计划
↓
生成节律解释
↓
生成鼓励文案
↓
返回结果
```

---

### 6.2 可选：健身房器械识别

```text
用户主动上传健身房照片
↓
VisionClient 识别器械
↓
得到 equipment_override
↓
重新生成本次训练建议
```

注意：

```text
不强制保存 Gym Profile。
不要求用户每次拍照。
```

---

### 6.3 可选：自拍身材分析

```text
用户主动上传自拍
↓
生成目标身材参考图 / 记录成长图
↓
保存 GeneratedAsset
```

注意：

```text
自拍分析不作为每日训练计划的必需输入。
```

---

### 6.4 可选：动作规范检测

```text
用户主动上传训练视频/照片
↓
VisionClient 检测动作
↓
输出常见错误提醒
```

注意：

```text
只做基础动作提醒，不做医疗级评估。
```

---

## 7. 数据库模型设计

### 7.1 User

```python
class User:
    id: UUID
    nickname: str
    gender: str | None
    age: int | None
    height_cm: float | None
    weight_kg: float | None
    goal: str
    experience_level: str
    created_at: datetime
    updated_at: datetime
```

---

### 7.2 WorkoutRecord

```python
class WorkoutRecord:
    id: UUID
    user_id: UUID
    date: date
    plan_id: UUID | None
    exercise_name: str
    muscle_group: str
    sets: int | None
    reps: int | None
    weight_kg: float | None
    duration_min: int | None
    perceived_effort: int | None
    completed: bool
    created_at: datetime
```

---

### 7.3 WorkoutPlan

```python
class WorkoutPlan:
    id: UUID
    user_id: UUID
    date: date
    title: str
    plan_type: str
    intensity: str
    duration_min: int
    source: str
    plan_json: dict
    rhythm_json: dict
    safety_notes: list[str]
    created_at: datetime
```

---

### 7.4 Exercise

```python
class Exercise:
    id: UUID
    name: str
    muscle_group: str
    equipment: str
    difficulty: str
    animation_url: str | None
    tips: list[str]
    common_mistakes: list[str]
    safety_notes: list[str]
```

---

### 7.5 GeneratedAsset

```python
class GeneratedAsset:
    id: UUID
    user_id: UUID
    asset_type: str
    input_url: str | None
    output_url: str | None
    metadata: dict
    created_at: datetime
```

---

## 8. API 设计

### 8.1 用户画像

#### 创建/更新用户画像

```http
POST /api/v1/users/profile
```

Request:

```json
{
  "nickname": "Chris",
  "gender": "male",
  "age": 24,
  "height_cm": 175,
  "weight_kg": 70,
  "goal": "gain_muscle",
  "experience_level": "beginner"
}
```

Response:

```json
{
  "user_id": "uuid",
  "nickname": "Chris",
  "goal": "gain_muscle"
}
```

---

### 8.2 今日训练建议

#### 生成今日训练建议

```http
POST /api/v1/plans/today
```

Request:

```json
{
  "user_id": "uuid",
  "location": {
    "city": "Shanghai",
    "lat": 31.2304,
    "lon": 121.4737
  },
  "manual_state": {
    "sleep_quality": "normal",
    "soreness_level": 2,
    "available_minutes": 45
  },
  "equipment_override": null,
  "rhythm_mode": true
}
```

Response:

```json
{
  "plan_id": "uuid",
  "title": "今日宜：中等强度上肢力量训练",
  "decision": {
    "should_train": true,
    "reason": "恢复状态正常，天气适合室内训练，近期下肢训练较多，今日建议上肢训练。"
  },
  "rhythm": {
    "yi": ["上肢训练", "动作标准", "稳定推进"],
    "ji": ["过量训练", "冲击极限重量"],
    "explanation": "今日节律偏向稳中求进，适合完成中等强度训练。"
  },
  "workout": {
    "duration_min": 45,
    "intensity": "medium",
    "items": [
      {
        "exercise_name": "哑铃卧推",
        "sets": 4,
        "reps": "8-12",
        "rest_seconds": 90,
        "animation_url": "/assets/animations/dumbbell_press.mp4",
        "tips": ["肩胛收紧", "下放时保持控制"]
      }
    ]
  },
  "safety_notes": [
    "如出现胸闷、头晕或关节疼痛，请立即停止训练。"
  ],
  "encouragement": "今天不用追求极限，稳定完成计划就是进步。"
}
```

---

### 8.3 训练打卡

```http
POST /api/v1/workouts/checkin
```

Request:

```json
{
  "user_id": "uuid",
  "plan_id": "uuid",
  "completed_items": [
    {
      "exercise_name": "哑铃卧推",
      "sets": 4,
      "reps": 10,
      "weight_kg": 20
    }
  ],
  "perceived_effort": 7,
  "note": "感觉还可以"
}
```

Response:

```json
{
  "ok": true,
  "feedback": "今天完成得不错。你已经连续训练 3 次，习惯正在形成。"
}
```

---

### 8.4 动作库

```http
GET /api/v1/exercises
```

Query:

```text
muscle_group=chest
equipment=dumbbell
```

---

### 8.5 可选：健身房器械识别

```http
POST /api/v1/multimodal/equipment-detect
```

Request:

```json
{
  "user_id": "uuid",
  "image_url": "https://example.com/gym.jpg"
}
```

Response:

```json
{
  "equipment": ["dumbbell", "smith_machine", "cable_machine"],
  "confidence": 0.86,
  "suggestion": "当前环境适合进行力量训练，可优先安排胸、背或腿部训练。"
}
```

---

### 8.6 可选：自拍目标身材

```http
POST /api/v1/multimodal/body-goal
```

Request:

```json
{
  "user_id": "uuid",
  "image_url": "https://example.com/selfie.jpg",
  "goal": "healthy_muscle_gain"
}
```

Response:

```json
{
  "asset_id": "uuid",
  "output_url": "https://example.com/generated.jpg",
  "disclaimer": "目标身材图仅供参考，实际变化受训练、饮食、睡眠和个体差异影响。"
}
```

---

### 8.7 可选：动作规范检测

```http
POST /api/v1/multimodal/form-check
```

Request:

```json
{
  "user_id": "uuid",
  "exercise_name": "深蹲",
  "video_url": "https://example.com/squat.mp4"
}
```

Response:

```json
{
  "issues": ["下蹲深度不足", "膝盖略微内扣"],
  "suggestions": ["降低重量", "注意膝盖方向与脚尖一致"],
  "disclaimer": "该结果仅为基础动作提醒，不构成医疗或康复建议。"
}
```

---

## 9. 核心代码骨架

### 9.1 app/main.py

```python
from fastapi import FastAPI
from app.api.v1.router import api_router
from app.core.config import settings

def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
    )
    app.include_router(api_router, prefix="/api/v1")
    return app

app = create_app()
```

---

### 9.2 app/core/config.py

```python
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    APP_NAME: str = "GymAI Coach"
    APP_VERSION: str = "0.1.0"

    DATABASE_URL: str
    REDIS_URL: str | None = None

    LLM_PROVIDER: str = "mock"
    VISION_PROVIDER: str = "mock"
    WEATHER_PROVIDER: str = "mock"

    model_config = SettingsConfigDict(env_file=".env")

settings = Settings()
```

---

### 9.3 app/api/v1/router.py

```python
from fastapi import APIRouter
from app.api.v1 import users, plans, workouts, exercises, multimodal, weather

api_router = APIRouter()

api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(plans.router, prefix="/plans", tags=["plans"])
api_router.include_router(workouts.router, prefix="/workouts", tags=["workouts"])
api_router.include_router(exercises.router, prefix="/exercises", tags=["exercises"])
api_router.include_router(multimodal.router, prefix="/multimodal", tags=["multimodal"])
api_router.include_router(weather.router, prefix="/weather", tags=["weather"])
```

---

### 9.4 schemas/plan.py

```python
from pydantic import BaseModel, Field
from typing import Literal
from uuid import UUID

class LocationInput(BaseModel):
    city: str | None = None
    lat: float | None = None
    lon: float | None = None

class ManualStateInput(BaseModel):
    sleep_quality: Literal["poor", "normal", "good"] = "normal"
    soreness_level: int = Field(default=0, ge=0, le=10)
    available_minutes: int = Field(default=45, ge=10, le=180)

class TodayPlanRequest(BaseModel):
    user_id: UUID
    location: LocationInput | None = None
    manual_state: ManualStateInput = ManualStateInput()
    equipment_override: list[str] | None = None
    rhythm_mode: bool = True

class WorkoutItem(BaseModel):
    exercise_name: str
    sets: int
    reps: str
    rest_seconds: int
    animation_url: str | None = None
    tips: list[str] = []

class RhythmOutput(BaseModel):
    yi: list[str]
    ji: list[str]
    explanation: str

class DecisionOutput(BaseModel):
    should_train: bool
    reason: str

class WorkoutOutput(BaseModel):
    duration_min: int
    intensity: Literal["low", "medium", "high"]
    items: list[WorkoutItem]

class TodayPlanResponse(BaseModel):
    plan_id: UUID | None = None
    title: str
    decision: DecisionOutput
    rhythm: RhythmOutput | None = None
    workout: WorkoutOutput | None = None
    safety_notes: list[str]
    encouragement: str
```

---

### 9.5 api/v1/plans.py

```python
from fastapi import APIRouter, Depends
from app.schemas.plan import TodayPlanRequest, TodayPlanResponse
from app.services.plan_service import PlanService
from app.api.deps import get_plan_service

router = APIRouter()

@router.post("/today", response_model=TodayPlanResponse)
async def generate_today_plan(
    request: TodayPlanRequest,
    service: PlanService = Depends(get_plan_service),
) -> TodayPlanResponse:
    return await service.generate_today_plan(request)
```

---

### 9.6 api/deps.py

```python
from app.services.plan_service import PlanService
from app.services.weather_service import WeatherService
from app.services.rhythm_service import RhythmService
from app.services.encouragement_service import EncouragementService
from app.services.exercise_service import ExerciseService
from app.engines.plan_engine import PlanEngine
from app.engines.safety_engine import SafetyEngine
from app.engines.recovery_engine import RecoveryEngine

def get_plan_service() -> PlanService:
    return PlanService(
        plan_engine=PlanEngine(),
        safety_engine=SafetyEngine(),
        recovery_engine=RecoveryEngine(),
        weather_service=WeatherService(),
        rhythm_service=RhythmService(),
        encouragement_service=EncouragementService(),
        exercise_service=ExerciseService(),
    )
```

---

### 9.7 services/plan_service.py

```python
from app.schemas.plan import TodayPlanRequest, TodayPlanResponse

class PlanService:
    def __init__(
        self,
        plan_engine,
        safety_engine,
        recovery_engine,
        weather_service,
        rhythm_service,
        encouragement_service,
        exercise_service,
    ):
        self.plan_engine = plan_engine
        self.safety_engine = safety_engine
        self.recovery_engine = recovery_engine
        self.weather_service = weather_service
        self.rhythm_service = rhythm_service
        self.encouragement_service = encouragement_service
        self.exercise_service = exercise_service

    async def generate_today_plan(self, request: TodayPlanRequest) -> TodayPlanResponse:
        weather = await self.weather_service.get_weather(request.location)
        recovery = self.recovery_engine.estimate_recovery(request.manual_state)

        safety_decision = self.safety_engine.check(
            weather=weather,
            recovery=recovery,
            manual_state=request.manual_state,
        )

        if not safety_decision.should_train:
            rhythm = self.rhythm_service.generate_rest_rhythm(
                weather=weather,
                recovery=recovery,
            )
            encouragement = self.encouragement_service.generate_rest_encouragement()
            return TodayPlanResponse(
                title="今日宜：恢复调整",
                decision=safety_decision,
                rhythm=rhythm,
                workout=None,
                safety_notes=safety_decision.safety_notes,
                encouragement=encouragement,
            )

        workout = self.plan_engine.generate(
            user_id=request.user_id,
            recovery=recovery,
            weather=weather,
            equipment_override=request.equipment_override,
            available_minutes=request.manual_state.available_minutes,
        )

        rhythm = None
        if request.rhythm_mode:
            rhythm = self.rhythm_service.generate_training_rhythm(
                workout=workout,
                weather=weather,
                recovery=recovery,
            )

        encouragement = self.encouragement_service.generate_training_encouragement(
            workout=workout,
            recovery=recovery,
        )

        return TodayPlanResponse(
            title=rhythm.explanation[:30] if rhythm else workout.title,
            decision=safety_decision,
            rhythm=rhythm,
            workout=workout,
            safety_notes=safety_decision.safety_notes,
            encouragement=encouragement,
        )
```

---

### 9.8 engines/safety_engine.py

```python
from dataclasses import dataclass

@dataclass
class SafetyDecision:
    should_train: bool
    reason: str
    safety_notes: list[str]

class SafetyEngine:
    def check(self, weather, recovery, manual_state) -> SafetyDecision:
        notes = [
            "如出现胸闷、头晕或关节疼痛，请立即停止训练。"
        ]

        if weather and weather.get("extreme_weather"):
            return SafetyDecision(
                should_train=False,
                reason="当前存在恶劣天气或出行风险，建议改为休息或居家低强度活动。",
                safety_notes=notes,
            )

        if manual_state.soreness_level >= 8:
            return SafetyDecision(
                should_train=False,
                reason="当前酸痛程度较高，建议优先恢复，避免加重疲劳。",
                safety_notes=notes,
            )

        if recovery["score"] < 35:
            return SafetyDecision(
                should_train=False,
                reason="当前恢复状态较差，不建议进行正式训练。",
                safety_notes=notes,
            )

        return SafetyDecision(
            should_train=True,
            reason="当前状态允许进行训练，但应根据恢复情况控制强度。",
            safety_notes=notes,
        )
```

---

### 9.9 engines/recovery_engine.py

```python
class RecoveryEngine:
    def estimate_recovery(self, manual_state) -> dict:
        score = 70

        if manual_state.sleep_quality == "poor":
            score -= 25
        elif manual_state.sleep_quality == "good":
            score += 10

        score -= manual_state.soreness_level * 4
        score = max(0, min(100, score))

        if score >= 75:
            level = "good"
        elif score >= 45:
            level = "normal"
        else:
            level = "poor"

        return {
            "score": score,
            "level": level,
        }
```

---

### 9.10 engines/plan_engine.py

```python
from app.schemas.plan import WorkoutOutput, WorkoutItem

class PlanEngine:
    def generate(
        self,
        user_id,
        recovery,
        weather,
        equipment_override,
        available_minutes: int,
    ) -> WorkoutOutput:
        # V1 先使用规则生成。
        # V2 再接入 LLM，根据动作库和训练历史生成个性化计划。

        intensity = "medium"
        if recovery["score"] < 50:
            intensity = "low"
        elif recovery["score"] > 80:
            intensity = "high"

        equipment = equipment_override or ["bodyweight", "dumbbell"]

        if "dumbbell" in equipment:
            items = [
                WorkoutItem(
                    exercise_name="哑铃卧推",
                    sets=4,
                    reps="8-12",
                    rest_seconds=90,
                    animation_url="/assets/animations/dumbbell_press.mp4",
                    tips=["肩胛收紧", "下放时保持控制"],
                ),
                WorkoutItem(
                    exercise_name="哑铃划船",
                    sets=4,
                    reps="10-12",
                    rest_seconds=90,
                    animation_url="/assets/animations/dumbbell_row.mp4",
                    tips=["保持背部稳定", "不要耸肩"],
                ),
            ]
        else:
            items = [
                WorkoutItem(
                    exercise_name="俯卧撑",
                    sets=4,
                    reps="8-15",
                    rest_seconds=60,
                    animation_url="/assets/animations/pushup.mp4",
                    tips=["核心收紧", "身体保持直线"],
                )
            ]

        return WorkoutOutput(
            duration_min=available_minutes,
            intensity=intensity,
            items=items,
        )
```

---

### 9.11 services/rhythm_service.py

```python
from app.schemas.plan import RhythmOutput

class RhythmService:
    def generate_training_rhythm(self, workout, weather, recovery) -> RhythmOutput:
        if recovery["level"] == "good":
            return RhythmOutput(
                yi=["力量训练", "稳定推进", "动作标准"],
                ji=["盲目冲击极限", "忽略热身"],
                explanation="今日节律偏稳，恢复状态良好，宜进行中等强度力量训练。",
            )

        if recovery["level"] == "normal":
            return RhythmOutput(
                yi=["基础训练", "控制强度", "完成计划"],
                ji=["过量训练", "连续加重量"],
                explanation="今日宜稳中求进，完成计划比追求突破更重要。",
            )

        return RhythmOutput(
            yi=["拉伸恢复", "轻量活动", "早睡"],
            ji=["高强度训练", "冲击个人纪录"],
            explanation="今日节律偏向恢复，建议降低强度，避免消耗过度。",
        )

    def generate_rest_rhythm(self, weather, recovery) -> RhythmOutput:
        return RhythmOutput(
            yi=["恢复", "拉伸", "补水", "早睡"],
            ji=["高强度训练", "户外长跑", "硬撑训练"],
            explanation="今日不宜强练，养精蓄锐也是训练的一部分。",
        )
```

---

### 9.12 services/encouragement_service.py

```python
class EncouragementService:
    def generate_training_encouragement(self, workout, recovery) -> str:
        if recovery["level"] == "good":
            return "今天状态不错，但真正重要的是稳定完成，而不是一次练到极限。"
        if recovery["level"] == "normal":
            return "今天按计划完成就很好。稳定训练会慢慢拉开差距。"
        return "今天降低强度不是退步，而是在为下一次更好地训练做准备。"

    def generate_rest_encouragement(self) -> str:
        return "休息不是偷懒。恢复好了，下一次训练才更有质量。"
```

---

### 9.13 services/weather_service.py

```python
class WeatherService:
    async def get_weather(self, location) -> dict:
        # V1 mock
        # V2 调用真实天气 API
        return {
            "temperature": 25,
            "condition": "normal",
            "air_quality": "good",
            "extreme_weather": False,
        }
```

---

### 9.14 services/multimodal_service.py

```python
class MultimodalService:
    def __init__(self, vision_client):
        self.vision_client = vision_client

    async def detect_equipment(self, image_url: str) -> dict:
        return await self.vision_client.detect_gym_equipment(image_url)

    async def generate_body_goal(self, image_url: str, goal: str) -> dict:
        return await self.vision_client.generate_body_goal(image_url, goal)

    async def check_form(self, video_url: str, exercise_name: str) -> dict:
        return await self.vision_client.check_exercise_form(video_url, exercise_name)
```

---

### 9.15 integrations/vision_client.py

```python
class VisionClient:
    async def detect_gym_equipment(self, image_url: str) -> dict:
        # TODO: 接入多模态模型
        return {
            "equipment": ["dumbbell", "cable_machine"],
            "confidence": 0.82,
        }

    async def generate_body_goal(self, image_url: str, goal: str) -> dict:
        # TODO: 接入图像生成/编辑模型
        return {
            "output_url": "https://example.com/generated-body-goal.jpg",
            "metadata": {
                "goal": goal,
                "disclaimer": "目标身材图仅供参考。",
            },
        }

    async def check_exercise_form(self, video_url: str, exercise_name: str) -> dict:
        # TODO: 接入姿态估计/视频理解模型
        return {
            "issues": [],
            "suggestions": ["保持动作稳定"],
        }
```

---

## 10. 节律解释层设计

### 10.1 目标

让用户感觉系统不是普通健身 App，而是能结合：

```text
天时
状态
节律
现实环境
```

给出今日建议。

---

### 10.2 底层决策权重

```text
安全因素：最高优先级
恢复状态：40%
训练历史：25%
天气环境：20%
用户目标：10%
节律解释：5%
```

节律层可以影响：

- 文案
- 今日宜忌
- 训练强度的小幅调整
- 休息/恢复的解释方式

节律层不能覆盖：

- 极端天气
- 身体不适
- 严重疲劳
- 安全规则

---

### 10.3 示例输出

```json
{
  "yi": ["上肢力量", "稳定推进", "动作标准"],
  "ji": ["盲目冲击极限", "跳过热身"],
  "explanation": "今日节律偏稳，恢复状态良好，适合进行中等强度力量训练。"
}
```

---

## 11. Prompt 边界

### 11.1 训练计划 Prompt 要求

LLM 必须遵守：

```text
你是一般健身建议助手，不是医生或康复师。
不要承诺训练结果。
不要给出医疗诊断。
不要建议极端减脂。
训练计划必须可执行、保守、安全。
如果用户状态较差，应建议休息或低强度训练。
```

---

### 11.2 节律解释 Prompt 要求

```text
你需要用“今日宜/今日忌”的形式解释训练建议。
解释要看起来有节律感和专业感。
但不能宣称能够预测命运。
不能制造恐惧。
不能说“不练会倒霉”。
不能让节律覆盖安全规则。
```

---

### 11.3 鼓励 Prompt 要求

```text
鼓励用户的行为，而不是只鼓励体重或外貌。
避免羞辱、焦虑、PUA式表达。
鼓励要温和、稳定、有陪伴感。
```

---

## 12. MVP 开发顺序

### Phase 1：核心闭环

目标：不接真实 AI，也能跑通产品。

实现：

- 用户画像
- 今日训练建议接口
- mock 天气
- mock 恢复评分
- 规则训练计划
- 节律解释
- 动画动作库
- 训练打卡
- 鼓励反馈

---

### Phase 2：真实外部服务

实现：

- 真实天气 API
- PostgreSQL 持久化
- Redis 缓存
- 训练历史参与计划生成
- Alembic 数据库迁移

---

### Phase 3：LLM 接入

实现：

- LLM 生成训练计划
- LLM 生成节律解释
- LLM 生成鼓励文案
- 加入输出 JSON Schema 校验
- 失败时回退到规则引擎

---

### Phase 4：多模态可选能力

实现：

- 健身房器械识别
- 自拍目标身材图
- 动作规范检测
- 图片/视频对象存储

---

### Phase 5：小程序前端

实现：

- 今日训练页
- 动作动画页
- 打卡页
- 可选拍照识别入口
- 可选自拍目标页

---

## 13. Codex 开发任务拆分

### Task 1：生成 FastAPI 项目骨架

要求：

- 按本文档目录创建项目
- 能启动 `/health`
- 能访问 OpenAPI 文档
- 使用 Pydantic v2

---

### Task 2：实现今日训练建议接口

要求：

- 实现 `/api/v1/plans/today`
- 不依赖数据库
- 使用 mock service
- 返回结构符合 `TodayPlanResponse`

---

### Task 3：实现动作库

要求：

- 内置 20 个常见动作
- 每个动作包含：
  - name
  - muscle_group
  - equipment
  - animation_url
  - tips
  - common_mistakes

---

### Task 4：实现训练打卡

要求：

- 实现 `/api/v1/workouts/checkin`
- 暂时内存存储
- 返回鼓励文案

---

### Task 5：接入 PostgreSQL

要求：

- SQLAlchemy 2.x
- Alembic
- User / WorkoutPlan / WorkoutRecord / Exercise 表
- 完成 seed 数据

---

### Task 6：接入真实天气服务

要求：

- 封装 WeatherClient
- 缓存天气结果
- 极端天气触发 SafetyEngine

---

### Task 7：接入 LLM

要求：

- 封装 LLMClient
- 使用 JSON Schema 约束输出
- LLM 失败回退规则引擎

---

### Task 8：接入可选多模态能力

要求：

- `/multimodal/equipment-detect`
- `/multimodal/body-goal`
- `/multimodal/form-check`
- 全部不影响主流程

---

## 14. 第一版验收标准

### 必须通过

```text
用户不拍照，也能生成今日训练建议。
天气恶劣时，系统能建议降低强度或休息。
恢复状态差时，系统能建议恢复。
每个动作能返回动画地址和动作要点。
训练完成后能生成鼓励反馈。
节律解释不能是随机抽签，要能和训练建议对应。
```

---

## 15. 最终架构冻结点

本项目长期固定为：

```text
今日训练建议为核心
节律解释为特色
多模态识别为可选增强
动画教学为执行辅助
AI陪伴为留存手段
```

不要演变为：

- 纯课程 App
- 纯算命 App
- 纯动作识别工具
- 纯身材生成工具
- 纯社交社区

---

## 16. 给 Codex 的首条指令建议

可以直接复制给 Codex：

```text
请根据 PROJECT_FRAMEWORK_CODE_SKELETON.md 创建一个 FastAPI 后端项目骨架。

要求：
1. 按文档目录结构生成代码。
2. 先实现 Phase 1，不接数据库，不接真实 AI，不接真实天气。
3. `/api/v1/plans/today` 必须可以返回 mock 今日训练建议。
4. `/api/v1/workouts/checkin` 必须可以返回鼓励反馈。
5. `/api/v1/exercises` 必须返回内置动作库。
6. 代码要模块化，后续方便接入 PostgreSQL、LLM、Vision、Weather API。
7. 不要实现 Gym Profile，不要强制拍照。
8. 多模态相关接口先写 mock。
```

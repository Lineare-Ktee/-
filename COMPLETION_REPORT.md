# GymAI Coach — 项目完成说明

> 版本：0.1.0 · 最后更新：2026-06-07  
> 一个以**今日训练建议**为核心的 AI 健身陪伴系统后端

---

## 目录

- [项目定位](#项目定位)
- [技术栈](#技术栈)
- [项目架构](#项目架构)
- [目录结构](#目录结构)
- [Phase 对照完成情况](#phase-对照完成情况)
- [API 一览](#api-一览)
- [核心数据流](#核心数据流)
- [测试覆盖](#测试覆盖)
- [启动方式](#启动方式)
- [配置说明](#配置说明)
- [与原始设计的差异说明](#与原始设计的差异说明)

---

## 项目定位

GymAI Coach 每天结合用户的目标、训练历史、恢复状态、天气现实因素和环境照片，给用户生成：

```
今天练不练
今天练什么
今天不练什么
为什么这么安排
如何安全完成
训练后如何鼓励用户坚持
```

核心公式：

```
现实决定能不能练     → 安全引擎 + 天气 + 恢复
科学决定练什么       → PlanEngine（LLM / 规则）
节律决定如何解释     → MysticSignalEngine（五行/节气/周易）
AI 负责陪用户坚持    → LLM 鼓励文案
```

---

## 技术栈

| 层 | 技术 | 版本 |
|---|---|---|
| 语言 | Python | 3.11+ |
| Web 框架 | FastAPI | ≥0.116 |
| 数据校验 | Pydantic v2 | — |
| ORM | SQLAlchemy | ≥2.0 |
| 数据库 | PostgreSQL（生产）/ SQLite（开发测试） | — |
| 迁移 | Alembic | ≥1.16 |
| 缓存 | Redis（可选，静默降级） | — |
| LLM | DeepSeek Chat / OpenAI | — |
| 视觉 | Qwen3.5（DashScope）/ Mock | — |
| 天气 | 高德地图 API / Mock | — |
| 测试 | pytest | ≥8.4 |
| 前端 | 原生 HTML + CSS + JS（SPA） | — |

---

## 项目架构

```
┌─────────────────────────────────────────────────────┐
│                  用户（浏览器/小程序）                │
└──────────────────┬──────────────────────────────────┘
                   │ HTTP
┌──────────────────▼──────────────────────────────────┐
│              FastAPI Backend (app/main.py)           │
│                                                    │
│  ┌──────────┐  ┌────────────────────────────────┐  │
│  │ /health  │  │        API v1 Router            │  │
│  │          │  │  /users  /plans  /workouts      │  │
│  │          │  │  /exercises  /multimodal        │  │
│  │          │  │  /stats                         │  │
│  └──────────┘  └───────┬────────────────────────┘  │
│                        │                            │
│  ┌─────────────────────▼──────────────────────────┐ │
│  │              Application Services                │ │
│  │  PlanService  ·  UserService  ·  WorkoutService  │ │
│  │  RhythmService ·  WeatherService                 │ │
│  │  ExerciseService ·  MultimodalService            │ │
│  │  EncouragementService ·  TrainingStatsService    │ │
│  └──────────┬────────────────────┬─────────────────┘ │
│             │                    │                    │
│  ┌──────────▼──────┐  ┌─────────▼─────────────────┐ │
│  │  Domain Engines  │  │  Integration Adapters     │ │
│  │  SafetyEngine   │  │  LLMClient (DeepSeek/OpenAI)│ │
│  │  RecoveryEngine │  │  VisionClient (Qwen3.5)   │ │
│  │  PlanEngine     │  │  WeatherClient (Amap)     │ │
│  │  MysticSignalEngine│ │  CacheClient (Redis)    │ │
│  └─────────────────┘  └─────────┬─────────────────┘ │
│                                  │                    │
│  ┌───────────────────────────────▼──────────────────┐│
│  │         Database / Redis / External APIs         ││
│  └──────────────────────────────────────────────────┘│
└──────────────────────────────────────────────────────┘
```

---

## 目录结构

```
d:\gym/
│
├── app/
│   ├── main.py                    # FastAPI 入口 + 全局异常处理 + 静态文件挂载
│   │
│   ├── core/
│   │   ├── config.py              # Settings（DB/LLM/视觉/天气/Redis 配置）
│   │   ├── exceptions.py          # 统一异常体系（GymAIError / NotFound / Validation / LLMError）
│   │   ├── logging.py             # 日志配置（开发文本 / 生产 JSON）
│   │   └── security.py            # URL 安全校验 / 文件扩展名白名单 / UUID 校验
│   │
│   ├── api/
│   │   ├── deps.py                # 依赖注入装配（LLM/Service/Engine 工厂）
│   │   └── v1/
│   │       ├── router.py          # 统一路由注册
│   │       ├── users.py           # POST/GET 用户画像
│   │       ├── plans.py           # POST 今日训练建议
│   │       ├── workouts.py        # POST 训练打卡
│   │       ├── exercises.py       # GET 动作库
│   │       ├── multimodal.py      # POST 多模态接口（3 个）
│   │       └── stats.py           # GET 训练统计看板
│   │
│   ├── schemas/
│   │   ├── plan.py                # 训练计划相关（请求/响应/RhythmContext/MysticSignalProfile）
│   │   ├── workout.py             # 打卡相关
│   │   ├── exercise.py            # 动作库
│   │   ├── multimodal.py          # 多模态 + PhotoAnalysisResult
│   │   ├── user.py                # 用户画像
│   │   ├── encouragement.py       # LLM 鼓励输出
│   │   └── stats.py               # 训练统计
│   │
│   ├── models/
│   │   ├── base.py                # SQLAlchemy Base + 命名约定
│   │   ├── user.py                # User
│   │   ├── workout.py             # WorkoutPlan + WorkoutRecord
│   │   └── exercise.py            # Exercise
│   │
│   ├── services/
│   │   ├── plan_service.py        # 【主编排】天气→恢复→安全→计划→节律→鼓励→持久化
│   │   ├── user_service.py        # 用户画像 CRUD
│   │   ├── workout_service.py     # 打卡写入 + 鼓励反馈
│   │   ├── exercise_service.py    # 动作库查询
│   │   ├── weather_service.py     # 天气（高德/mock，带 Redis 缓存）
│   │   ├── rhythm_service.py      # 节律解释（LLM → 规则回退，五行/节气/周易）
│   │   ├── rhythm_context_service.py    # 节律上下文构建
│   │   ├── rhythm_prompt_service.py     # 节律 LLM Prompt
│   │   ├── encouragement_service.py     # 鼓励文案（LLM → 规则回退）
│   │   ├── encouragement_prompt_service.py # 鼓励 LLM Prompt
│   │   ├── plan_prompt_service.py       # 训练计划 LLM Prompt
│   │   ├── multimodal_service.py        # 多模态编排 + photo_to_plan
│   │   ├── workout_history_service.py   # 训练历史聚合
│   │   └── training_stats_service.py    # 训练统计看板
│   │
│   ├── engines/
│   │   ├── safety_engine.py       # 安全判断（天气/酸痛/恢复/疲劳累积）
│   │   ├── recovery_engine.py     # 恢复评分（睡眠/酸痛/连续训练衰减）
│   │   ├── plan_engine.py         # 计划生成（LLM → 规则回退，基于用户目标/经验）
│   │   └── mystic_signal_engine.py # 节律融合（五行/节气/周易/天气/历史）
│   │
│   ├── integrations/
│   │   ├── llm_client.py          # LLM 双客户端（OpenAI + DeepSeek，JSON Schema 校验）
│   │   ├── vision_client.py       # 视觉客户端（Qwen3.5 / Mock + 工厂方法）
│   │   ├── weather_client.py      # 高德天气客户端（中文→英文映射，极端/高温/湿度检测）
│   │   └── cache.py               # Redis 异步缓存（连接失败静默降级）
│   │
│   ├── data/
│   │   ├── exercise_catalog.py    # 20 个内置动作
│   │   └── rhythm_mappings.py     # 五行/节气/周易/天气映射数据
│   │
│   ├── db/
│   │   ├── session.py             # 数据库 Session 管理（自动建表）
│   │   └── seed.py                # 动作库 Seed 脚本
│   │
│   └── static/                    # Web 前端
│       ├── index.html             # SPA 主页面（6 个视图）
│       ├── css/style.css          # 暗色/亮色双主题
│       └── js/app.js              # 前端应用逻辑
│
├── alembic/
│   ├── env.py                     # Alembic 环境配置
│   └── versions/
│       └── 20260606_2200_initial_schema.py  # 初始迁移
│
├── tests/
│   ├── conftest.py                # 测试基础设施（SQLite + mock LLM）
│   ├── test_api.py                # API 层回归测试（11 个）
│   ├── test_database_module.py    # 数据库模块测试
│   ├── test_plan_engine.py        # PlanEngine 规则测试
│   ├── test_plan_engine_llm.py    # PlanEngine LLM 路径测试（13 个）
│   ├── test_plan_service.py       # PlanService 集成测试
│   ├── test_plan_persistence.py   # 计划持久化测试（4 个）
│   ├── test_safety_engine.py      # 安全引擎 + 疲劳检测测试
│   ├── test_recovery_engine.py    # 恢复评分 + 疲劳衰减测试
│   ├── test_mystic_signal_engine.py # 节律融合测试
│   ├── test_rhythm_service.py     # 节律服务测试
│   ├── test_rhythm_service_llm.py # 节律 LLM 测试
│   ├── test_rhythm_mappings.py    # 节气/五行映射测试
│   ├── test_rhythm_context_service.py
│   ├── test_rhythm_prompt_service.py
│   ├── test_encouragement_service.py  # 鼓励文案测试（14 个）
│   ├── test_user_profile.py       # 用户画像测试（26 个）
│   ├── test_photo_to_plan_flow.py # 照片→计划测试（16 个）
│   ├── test_stats_api.py          # 统计看板测试
│   ├── test_weather_service.py    # 天气服务测试
│   ├── test_workout_service.py    # 打卡服务测试
│   ├── test_workout_history_service.py
│   ├── test_exercise_service.py   # 动作库测试
│   ├── test_llm_client.py         # LLM 客户端测试
│   └── test_postgres_configuration.py # PostgreSQL 配置测试
│
├── .env                           # 环境变量（含密钥）
├── .env.example                   # 环境变量模板
├── docker-compose.yml             # PostgreSQL 容器
├── alembic.ini                    # Alembic 配置
├── pyproject.toml                 # Python 项目配置 + 依赖
├── gymai.db                       # SQLite 开发数据库（自动生成）
├── PROJECT_FRAMEWORK_CODE_SKELETON.md  # 原始设计文档
├── PHASE1_COMPLETION_STATUS.md    # Phase 1 完成报告
├── TEAM_COLLABORATION_SPLIT.md    # 协作分工文档
└── PHOTO_TO_PLAN_TASKS.md        # Photo-to-Plan 任务计划
```

---

## Phase 对照完成情况

### Phase 1：核心闭环 — ✅ 全部完成

| 功能 | 状态 | 说明 |
|------|------|------|
| 用户画像 | ✅ | CRUD API + 影响计划生成 |
| 今日训练建议 | ✅ | 完整编排链路 |
| 天气（mock→真实） | ✅ | 高德 API + 缓存 |
| 恢复评分 | ✅ | 含疲劳累积衰减 |
| 训练计划 | ✅ | LLM → 规则回退 |
| 节律解释 | ✅ | LLM → 规则，五行/节气/周易 |
| 动作库 | ✅ | 20 个内置动作，按肌群/器械筛选 |
| 训练打卡 | ✅ | 数据库持久化 |
| 鼓励反馈 | ✅ | LLM → 规则回退 |

### Phase 2：真实外部服务 — ✅ 接近完成

| 功能 | 状态 | 说明 |
|------|------|------|
| 天气 API | ✅ | 高德地图 |
| 数据库 | ✅ | SQLAlchemy 2.x + PostgreSQL |
| 缓存 | ✅ | Redis（连接失败静默降级） |
| 训练历史参与计划 | ✅ | 肌群轮换 + 疲劳累积检测 |
| Alembic 迁移 | ✅ | 已有初始迁移文件 |

### Phase 3：LLM 接入 — ✅ 全部完成

| 功能 | 状态 | LLM | 回退 |
|------|------|-----|------|
| 训练计划生成 | ✅ | DeepSeek | 规则引擎 |
| 节律解释 | ✅ | DeepSeek | 规则引擎 |
| 鼓励文案 | ✅ | DeepSeek | 规则文案 |
| JSON Schema 校验 | ✅ | 三层全部使用 | — |
| 失败回退 | ✅ | 三处均已实现 | — |

### Phase 4：多模态 — ✅ 部分完成

| 功能 | 状态 | 说明 |
|------|------|------|
| 健身房器械识别 | ✅ | Qwen3.5-VL / Mock |
| 自拍目标身材图 | ⬜ | Mock 骨架 |
| 动作规范检测 | ⬜ | Mock 骨架 |
| 对象存储 | ⬜ | 未实现 |

### Phase 5：前端 — ✅ Web 端完成

| 功能 | 状态 |
|------|------|
| 首页看板 | ✅ |
| 个人档案页 | ✅ |
| 今日训练页（含 AI 生成） | ✅ |
| 训练打卡页 | ✅ |
| 训练统计看板 | ✅ |
| 动作库浏览 | ✅ |
| 暗色/亮色主题 | ✅ |

---

## API 一览

| 方法 | 路径 | 说明 |
|------|------|------|
| `GET` | `/health` | 服务健康检查 |
| `GET` | `/` | Web 前端首页 |
| `POST` | `/api/v1/users/profile` | 创建/更新用户画像 |
| `GET` | `/api/v1/users/{id}/profile` | 获取用户画像 |
| `POST` | `/api/v1/plans/today` | 生成今日训练建议（核心接口） |
| `POST` | `/api/v1/workouts/checkin` | 训练打卡 |
| `GET` | `/api/v1/exercises` | 查询动作库（支持 muscle_group / equipment 过滤） |
| `GET` | `/api/v1/stats/{id}` | 训练统计数据 |
| `POST` | `/api/v1/multimodal/equipment-detect` | 照片识别器械 |
| `POST` | `/api/v1/multimodal/body-goal` | 自拍目标身材（Mock） |
| `POST` | `/api/v1/multimodal/form-check` | 动作规范检测（Mock） |

### 核心接口 `POST /api/v1/plans/today` 请求示例

```json
{
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "location": { "city": "上海" },
  "manual_state": {
    "sleep_quality": "good",
    "soreness_level": 2,
    "available_minutes": 45
  },
  "equipment_override": ["dumbbell"],
  "rhythm_mode": true,
  "image_url": "https://example.com/gym.jpg"
}
```

### 核心接口响应示例

```json
{
  "plan_id": "550e8400-e29b-41d4-a716-446655440001",
  "title": "今日宜：哑铃上肢增肌训练",
  "decision": {
    "should_train": true,
    "reason": "当前状态允许进行训练，但应根据恢复情况控制强度。"
  },
  "rhythm": {
    "theme": "稳定推进",
    "yi": ["按计划推进", "动作标准", "稳定输出"],
    "ji": ["盲目冲击极限", "忽略热身"],
    "explanation": "当前节律主题为「稳定推进」，芒种阶段宜先稳再进。...",
    "risk_level": "low",
    "source_tags": ["recovery_good", "zhouyi_jian", "solar_term_mangzhong"]
  },
  "workout": {
    "title": "今日宜：哑铃上肢增肌训练",
    "target_group": "chest",
    "duration_min": 45,
    "intensity": "medium",
    "items": [
      {
        "exercise_name": "哑铃卧推",
        "sets": 4,
        "reps": "8-12",
        "rest_seconds": 90,
        "animation_url": "/assets/animations/dumbbell_press.mp4",
        "tips": ["肩胛收紧", "下放时保持控制", "核心稳定"]
      }
    ]
  },
  "safety_notes": ["如出现胸闷、头晕或关节疼痛，请立即停止训练。"],
  "encouragement": "今天状态不错，但真正重要的是稳定完成，而不是一次练到极限。",
  "environment_source": "根据照片识别到的器械（dumbbell），已调整训练计划。"
}
```

---

## 核心数据流

```
用户请求今日建议
  │
  ▼
读取用户画像                            ← UserService
  │
  ▼
获取天气（高德 API / 缓存 Redis）        ← AmapWeatherClient + CacheClient
  │
  ▼
计算恢复评分 + 疲劳衰减                 ← RecoveryEngine
  │
  ▼
安全规则判断                            ← SafetyEngine
  │  ├─ 极端天气 → 休息
  │  ├─ 高酸痛 ≥ 8 → 休息
  │  ├─ 恢复 < 35 → 休息
  │  ├─ 连续训练 ≥ 5 + 恢复 < 55 → 休息
  │  └─ 高强度 ≥ 3 + 恢复 < 60 → 建议降低强度
  │
  ▼
（可选）照片分析 → 设备覆盖             ← Qwen3.5 / Mock VisionClient
  │
  ▼
生成训练计划                           ← PlanEngine
  │  ├─ LLM（DeepSeek → JSON Schema）
  │  └─ 规则回退（基于目标/经验/历史）
  │
  ▼
计划持久化到 WorkoutPlan 表             ← 返回真实 plan_id
  │
  ▼
生成节律解释                           ← MysticSignalEngine + RhythmService
  │  ├─ LLM（DeepSeek → JSON Schema）
  │  └─ 规则回退（主题/五行/节气/周易）
  │
  ▼
生成鼓励文案                           ← EncouragementService
  │  ├─ LLM（DeepSeek → JSON Schema）
  │  └─ 规则回退（基于恢复等级）
  │
  ▼
返回结果（含 plan_id + environment_source）
```

---

## 测试覆盖

**25 个测试文件，超过 150 个测试用例，全部通过。**

| 测试文件 | 数量 | 覆盖内容 |
|---------|------|---------|
| test_api.py | 11 | API 层回归 |
| test_plan_engine.py | 5 | PlanEngine 规则 |
| test_plan_engine_llm.py | 13 | LLM 生成 + 回退 |
| test_plan_service.py | 6 | PlanService 集成 |
| test_plan_persistence.py | 4 | 计划持久化 |
| test_safety_engine.py | 8 | 安全规则 + 疲劳检测 |
| test_recovery_engine.py | 7 | 恢复评分 + 疲劳衰减 |
| test_encouragement_service.py | 14 | 鼓励文案 LLM + 规则 |
| test_user_profile.py | 26 | 用户画像全链路 |
| test_photo_to_plan_flow.py | 16 | 照片→计划全链路 |
| test_stats_api.py | 3 | 统计看板 |
| test_rhythm_*.py | 8 | 节律系统全链路 |
| test_exercise_service.py | 4 | 动作库 |
| test_workout_service.py | 3 | 打卡 |
| test_weather_service.py | 4 | 天气 |
| test_database_module.py | 4 | 数据库 |
| test_llm_client.py | 5 | LLM 客户端 |
| test_mystic_signal_engine.py | 2 | 节律融合 |
| 其他 | 约 8 | 配置/历史/等 |

---

## 启动方式

### 开发环境

```bash
# 启动服务（开发模式，热重载）
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8080

# 访问
# 前端：http://127.0.0.1:8080/
# API 文档：http://127.0.0.1:8080/docs
# 健康检查：http://127.0.0.1:8080/health
```

### PostgreSQL（可选）

```bash
docker-compose up -d     # 启动 PostgreSQL
# 或保持 SQLite，默认使用 gymai.db
```

### Redis（可选）

```bash
# 不启动 Redis 不影响运行，缓存自动静默降级
```

### 运行测试

```bash
python -m pytest                     # 全量
python -m pytest -v                  # 详细输出
python -m pytest tests/test_api.py   # 单一文件
```

---

## 配置说明

配置文件：`.env` 和 `app/core/config.py`

```ini
# LLM
LLM_PROVIDER=deepseek                # deepseek / openai / mock
DEEPSEEK_API_KEY=sk-...              # DeepSeek API 密钥
DEEPSEEK_MODEL=deepseek-chat

# 数据库
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/gymai
# 空值或不设则用 SQLite（tests/conftest.py 自动覆盖为 SQLite）

# 视觉识别
VISION_PROVIDER=mock                 # mock / qwen
VISION_MODEL=qwen3.5-plus
QWEN_VL_API_KEY=sk-...               # 阿里云 DashScope 密钥

# 天气
WEATHER_PROVIDER=amap                # mock / amap
AMAP_API_KEY=...                     # 高德 Web 服务 Key

# Redis（可选）
REDIS_URL=redis://localhost:6379/0
```

---

## 与原始设计的差异说明

### 超出原始设计的增强

| 项目 | 原始设计 | 当前实现 |
|------|---------|---------|
| 数据层 | Phase 1 不接数据库 | SQLAlchemy 2.x 已完整实现 |
| LLM 客户端 | Phase 3 计划 | Phase 1 已完成（DeepSeek + OpenAI 双客户端） |
| 计划持久化 | 未提及 | 生成计划自动存入 WorkoutPlan 表，返回真实 plan_id |
| 疲劳累积检测 | 未提及 | SafetyEngine + RecoveryEngine 接入训练历史数据 |
| 训练统计看板 | 未提及 | GET /api/v1/stats/{id} |
| 节律系统 | 简单规则 | 五行映射、二十四节气推演、周易卦象、LLM 生成 |
| 照片→计划 | 未提及完整链路 | Image URL → Qwen3.5 → equipment_override → 计划变更 |
| Web 前端 | 未提及（计划小程序） | HTML/CSS/JS SPA 完成 |
| 异常处理体系 | 未提及 | 统一异常类 + 全局 Handler |
| Redis 缓存 | 未提及配置 | 异步 Redis 客户端，天气缓存 30 分钟 |
| 日志配置 | 未提及 | 按模块级别配置，开发/生产两种格式 |

### 未实现（不影响核心链路）

- 自拍目标身材图（Mock 骨架存在，无真实模型）
- 动作规范检测（Mock 骨架存在，无真实模型）
- 图片/视频对象存储
- Redis 在更多场景的使用（目前仅天气缓存）
- 小程序前端

---

## 开发总结

项目从 Phase 1 核心闭环开始，经历了以下阶段的演进：

1. **骨架搭建** — FastAPI 项目结构 + mock 服务
2. **核心链路完善** — PlanService 编排 + 规则引擎
3. **数据层落地** — SQLAlchemy + Alembic + 持久化
4. **用户画像** — CRUD API + 计划个性化
5. **外部服务接入** — 高德天气 + Redis 缓存
6. **AI 能力接入** — LLM 生成计划/节律/鼓励（DeepSeek）
7. **视觉能力接入** — 照片分析 → 计划调整（Qwen3.5）
8. **安全体系** — 疲劳累积检测 + 异常处理 + 安全校验
9. **前端交付** — Web SPA 完整界面
10. **测试覆盖** — 25 个文件，150+ 测试用例

当前状态：**核心后端功能完备，可以直接对外提供服务。**

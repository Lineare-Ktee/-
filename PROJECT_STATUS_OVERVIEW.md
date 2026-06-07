# 项目现状总览

## 1. 项目定位

本项目是一个以 FastAPI 为核心的健身推荐后端原型，目标是围绕“今天该不该练、练什么、为什么这么练”提供可解释的训练建议。

当前版本已经从文档阶段进入“可运行原型阶段”，具备：

- 训练建议生成
- 训练打卡与历史记录
- 动作库查询
- mock 多模态能力
- PostgreSQL 数据库底座
- Alembic 迁移能力
- 自动化测试

## 2. 已完成工作

### 2.1 工程基础

- 已完成 Python 项目初始化与依赖管理
- 已完成 FastAPI 应用入口与路由注册
- 已完成配置管理与 `.env` 示例
- 已完成 Docker 本地 PostgreSQL 启动配置
- 已完成 Alembic 基础配置与初始 migration

### 2.2 API 能力

当前已实现以下接口：

- `GET /health`
- `POST /api/v1/plans/today`
- `POST /api/v1/workouts/checkin`
- `GET /api/v1/exercises`
- `POST /api/v1/multimodal/equipment-detect`
- `POST /api/v1/multimodal/body-goal`
- `POST /api/v1/multimodal/form-check`

### 2.3 核心推荐链路

- 已完成恢复状态评估 `RecoveryEngine`
- 已完成安全判断 `SafetyEngine`
- 已完成训练计划生成 `PlanEngine`
- 已完成计划编排 `PlanService`
- 已完成节律文案基础版 `RhythmService`
- 已完成鼓励文案基础版 `EncouragementService`

### 2.4 数据层

- 已接入 SQLAlchemy
- 已建立 `users`、`exercises`、`workout_plans`、`workout_records` 模型
- 已完成 PostgreSQL 默认配置
- 已完成 SQLite 测试隔离配置
- 已完成初始 Alembic migration
- 已完成动作库 seed 逻辑

### 2.5 已接入数据库的业务模块

- `WorkoutService` 已切换到数据库版
- `ExerciseService` 已切换到数据库版
- `WorkoutHistoryService` 已基于 `workout_records` 汇总最近训练历史
- `plans/today` 已开始消费真实训练历史，能根据近期训练分布调整推荐肌群

### 2.6 测试与验证

- 已建立接口测试
- 已建立规则引擎测试
- 已建立服务层测试
- 已建立数据库模块测试
- 已建立 PostgreSQL 配置测试
- 当前执行 `pytest -q` 全量通过

## 3. 当前整体框架

### 3.1 目录结构

```text
app/
  api/
    deps.py
    v1/
      plans.py
      workouts.py
      exercises.py
      multimodal.py
      router.py
  core/
    config.py
  data/
    exercise_catalog.py
  db/
    session.py
    seed.py
  engines/
    recovery_engine.py
    safety_engine.py
    plan_engine.py
  integrations/
    vision_client.py
  models/
    base.py
    user.py
    exercise.py
    workout.py
  schemas/
    plan.py
    workout.py
    exercise.py
    multimodal.py
  services/
    plan_service.py
    workout_service.py
    workout_history_service.py
    exercise_service.py
    weather_service.py
    rhythm_service.py
    encouragement_service.py
    multimodal_service.py
  main.py

alembic/
  env.py
  versions/
    20260606_2200_initial_schema.py

tests/
  conftest.py
  test_api.py
  test_recovery_engine.py
  test_safety_engine.py
  test_plan_engine.py
  test_plan_service.py
  test_workout_service.py
  test_workout_history_service.py
  test_exercise_service.py
  test_weather_service.py
  test_database_module.py
  test_postgres_configuration.py
```

### 3.2 分层职责

#### 路由层 `app/api`

负责接收 HTTP 请求、参数校验、调用服务层，不承载复杂业务规则。

#### Schema 层 `app/schemas`

负责定义 API 输入输出协议，保证前后端交互结构稳定。

#### Engine 层 `app/engines`

负责规则判断与推荐逻辑，是“今天怎么练”的核心计算层。

- `RecoveryEngine`：估算恢复分
- `SafetyEngine`：判断今天是否适合训练
- `PlanEngine`：生成训练计划与动作组合

#### Service 层 `app/services`

负责编排业务流程与整合依赖，是系统的应用层。

- `PlanService`：串联天气、恢复、安全、训练计划、节律、鼓励
- `WorkoutService`：训练打卡落库
- `WorkoutHistoryService`：训练历史汇总
- `ExerciseService`：动作库查询
- `WeatherService`：天气服务，当前为 mock
- `RhythmService`：节律文案生成，当前为基础模板版
- `EncouragementService`：鼓励文案生成
- `MultimodalService`：多模态能力封装

#### 数据层 `app/models` + `app/db`

负责数据库连接、ORM 模型和种子数据初始化。

#### 集成层 `app/integrations`

负责与外部能力对接，目前 `VisionClient` 仍为 mock。

## 4. 当前核心数据流

### 4.1 今日计划生成

`POST /api/v1/plans/today` 当前流程如下：

1. 获取天气信息
2. 计算恢复状态
3. 查询最近训练历史
4. 进行安全判断
5. 若不适合训练，返回恢复型建议
6. 若适合训练，生成训练计划
7. 生成节律文案
8. 生成鼓励文案
9. 返回完整计划响应

### 4.2 训练打卡

`POST /api/v1/workouts/checkin` 当前流程如下：

1. 校验或自动补建用户
2. 解析计划关联关系
3. 根据动作名解析肌群
4. 将完成记录写入 `workout_records`
5. 返回保存数量与鼓励反馈

### 4.3 动作推荐与历史联动

`PlanEngine` 当前已具备基础历史联动能力：

- 根据最近 7 天训练记录汇总各肌群训练次数
- 优先推荐近期训练较少的肌群
- 在哑铃/徒手条件下使用不同动作集
- 根据恢复分调整训练强度

## 5. 当前数据库结构

### 5.1 核心表

- `users`
  - 用户基础信息
- `exercises`
  - 动作库
- `workout_plans`
  - 训练计划存档
- `workout_records`
  - 训练完成记录

### 5.2 当前实际使用情况

- `exercises`：已被 `ExerciseService` 和 `WorkoutService` 使用
- `workout_records`：已被 `WorkoutService` 写入，并被 `WorkoutHistoryService` 查询
- `users`：打卡时可自动补建
- `workout_plans`：模型已存在，但当前还没有完整接入生成计划后的持久化

## 6. 当前已具备的产品能力

- 可以根据用户主观状态生成当日训练建议
- 可以在极端天气、酸痛过高、恢复过差时阻断训练
- 可以根据器械条件切换推荐动作
- 可以记录训练完成情况
- 可以根据近期训练历史调整推荐肌群
- 可以返回基础节律文案和鼓励文案
- 可以提供 mock 多模态接口用于后续扩展

## 7. 当前仍未完成的部分

以下能力仍属于下一阶段重点：

- 节律文案策略仍是基础模板版，尚未形成完整规则引擎
- 天气服务仍是 mock，未接入真实天气 API
- 多模态能力仍是 mock，未接入真实视觉模型
- `workout_plans` 还未形成完整的计划落库存档链路
- 推荐逻辑还没有统一评分模型，恢复、天气、历史仍是分散判断
- 训练历史摘要还不够丰富，暂未包含连续训练天数、总负荷、高强度密度等指标
- 还没有用户认证、权限、正式日志、监控和上线部署方案

## 8. 当前阶段判断

从工程角度看，项目已经完成了“后端原型可运行 + 数据底座可用 + 核心链路打通”的阶段。

如果按成熟度判断：

- 已完成：后端原型、规则推荐基础版、数据库底座、迁移能力、测试基础网
- 正在进入：推荐逻辑增强、文案引擎增强、真实外部服务接入
- 尚未开始或未完成：生产级账号体系、观测性、正式部署与运维方案

## 9. 建议的下一步

最建议优先推进这三项：

1. 把“恢复状态 + 训练历史 + 天气”整合成显式评分模型
2. 把节律文案方案从提纲扩写成可执行策略，并升级 `RhythmService`
3. 把生成出的 `workout_plans` 正式落库，形成“推荐 - 执行 - 回看”的闭环

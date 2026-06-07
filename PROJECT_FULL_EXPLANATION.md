# 项目完整说明

## 1. 项目定位

本项目是一个以 FastAPI 为核心的健身推荐后端，核心目标不是做泛健身工具，而是围绕：

- 今天该不该练
- 今天练什么
- 为什么这样练

输出一条可解释、可扩展、可测试的训练建议链路。

项目当前已经同时具备：

- 规则驱动训练建议
- 数据库持久化
- 训练历史反哺推荐
- 节律文案系统
- 周易 / 五行 / 节气驱动的玄学解释层
- 真实 LLM 接入能力

---

## 2. 当前技术栈

### 后端

- FastAPI
- Pydantic
- SQLAlchemy
- Alembic

### 数据库

- PostgreSQL 作为默认开发/部署数据库
- SQLite 作为测试隔离数据库

### LLM

- DeepSeek
- OpenAI
- provider 可切换

### 当前多模态

- 接口骨架已完成
- 视觉能力仍以 mock 为主

---

## 3. 当前整体架构

### 3.1 路由层

- [app/api/v1/plans.py](<D:/gym/app/api/v1/plans.py:1>)
- [app/api/v1/workouts.py](<D:/gym/app/api/v1/workouts.py:1>)
- [app/api/v1/exercises.py](<D:/gym/app/api/v1/exercises.py:1>)
- [app/api/v1/multimodal.py](<D:/gym/app/api/v1/multimodal.py:1>)

职责：

- 接收 HTTP 请求
- 做基础参数校验
- 调用服务层

### 3.2 服务层

- [app/services/plan_service.py](<D:/gym/app/services/plan_service.py:1>)
- [app/services/workout_service.py](<D:/gym/app/services/workout_service.py:1>)
- [app/services/exercise_service.py](<D:/gym/app/services/exercise_service.py:1>)
- [app/services/workout_history_service.py](<D:/gym/app/services/workout_history_service.py:1>)
- [app/services/rhythm_service.py](<D:/gym/app/services/rhythm_service.py:1>)
- [app/services/rhythm_prompt_service.py](<D:/gym/app/services/rhythm_prompt_service.py:1>)
- [app/services/rhythm_context_service.py](<D:/gym/app/services/rhythm_context_service.py:1>)
- [app/services/multimodal_service.py](<D:/gym/app/services/multimodal_service.py:1>)

职责：

- 编排业务流程
- 串联规则引擎、数据库、LLM 和外部能力

### 3.3 规则与信号层

- [app/engines/recovery_engine.py](<D:/gym/app/engines/recovery_engine.py:1>)
- [app/engines/safety_engine.py](<D:/gym/app/engines/safety_engine.py:1>)
- [app/engines/plan_engine.py](<D:/gym/app/engines/plan_engine.py:1>)
- [app/engines/mystic_signal_engine.py](<D:/gym/app/engines/mystic_signal_engine.py:1>)

职责：

- 恢复评分
- 安全阻断
- 训练计划生成
- 多玄学信号融合

### 3.4 配置与映射层

- [app/data/exercise_catalog.py](<D:/gym/app/data/exercise_catalog.py:1>)
- [app/data/rhythm_mappings.py](<D:/gym/app/data/rhythm_mappings.py:1>)

职责：

- 动作库种子数据
- 五行 / 二十四节气 / 周易 / 主题映射

### 3.5 集成层

- [app/integrations/llm_client.py](<D:/gym/app/integrations/llm_client.py:1>)
- [app/integrations/vision_client.py](<D:/gym/app/integrations/vision_client.py:1>)

职责：

- 对接真实 LLM
- 封装视觉能力

### 3.6 数据层

- [app/db/session.py](<D:/gym/app/db/session.py:1>)
- [app/models/user.py](<D:/gym/app/models/user.py:1>)
- [app/models/exercise.py](<D:/gym/app/models/exercise.py:1>)
- [app/models/workout.py](<D:/gym/app/models/workout.py:1>)
- [alembic/versions/20260606_2200_initial_schema.py](<D:/gym/alembic/versions/20260606_2200_initial_schema.py:1>)

职责：

- 数据库连接
- ORM 模型
- 迁移能力

---

## 4. 当前已完成的能力

### 4.1 基础后端能力

- FastAPI 项目骨架完成
- 健康检查接口完成
- v1 路由结构完成
- 依赖注入完成
- OpenAPI 文档可用

### 4.2 训练计划主链路

- `plans/today` 已可用
- 恢复状态计算已完成
- 安全判断已完成
- 训练计划生成已完成
- 训练建议标题、强度、动作列表可返回

### 4.3 历史驱动推荐

- 训练打卡已持久化到数据库
- 训练历史可按最近 7 天汇总
- 近期高频肌群会影响当天推荐
- 连续训练天数、高主观强度次数已进入摘要

### 4.4 数据库能力

- PostgreSQL 默认配置完成
- SQLite 测试隔离完成
- Alembic 初始 migration 完成
- `users / exercises / workout_plans / workout_records` 模型可用
- `ExerciseService` 和 `WorkoutService` 已切到数据库版

### 4.5 节律系统

- 五行映射已完成
- 二十四节气映射已完成
- 周易映射已完成
- 多玄学信号融合已完成
- `RhythmContext` 统一上下文已完成
- 规则文案与 LLM 文案双链路已完成

### 4.6 真实 LLM 接入

- OpenAI provider 已接入
- DeepSeek provider 已接入
- `RhythmPromptService` 已能生成训练日/恢复日 prompt
- `RhythmService` 已支持 LLM 优先、规则回退
- 基础重试、调用日志、回退标记已完成
- 已完成真实 DeepSeek 在线联调

### 4.7 项目安全与工程能力

- `.env` 读取已接好
- `.gitignore` 已补齐，避免误传密钥
- 测试环境会强制关闭真实 LLM
- `python -m pip install -e .` 已修复可用

### 4.8 测试

当前自动化测试覆盖：

- API 层
- 数据库层
- 规则引擎层
- 节律映射层
- 玄学融合层
- LLM client 层
- LLM 回退层

当前测试结果：

- `pytest` 通过 `67` 个测试

---

## 5. 当前未完成的能力

### 5.1 多模态真实接入

虽然已经有：

- [app/api/v1/multimodal.py](<D:/gym/app/api/v1/multimodal.py:1>)
- [app/services/multimodal_service.py](<D:/gym/app/services/multimodal_service.py:1>)
- [app/integrations/vision_client.py](<D:/gym/app/integrations/vision_client.py:1>)

但目前仍然是 mock，尚未完成：

- 真实器械识别
- 照片影响训练计划主链路
- 视觉结果落地到 `plans/today`

### 5.2 照片生成训练计划

这条链路目前还未打通，主要缺：

- 照片分析结果 schema
- 视觉输出转 `equipment_override`
- 照片分析结果接回 `PlanService`
- 从照片输入到计划变化的端到端测试

### 5.3 训练计划落库存档闭环

`WorkoutPlan` 模型已经存在，但还没有完整形成：

- 生成计划后自动存库
- 计划与打卡记录绑定
- 计划回看与对比分析

### 5.4 鼓励文案的真实 LLM 化

目前真实 LLM 只接入了节律文案，`EncouragementService` 仍然是规则模板。

### 5.5 生产级观测

当前只做了最小稳态能力，还未完成：

- 集中的结构化日志输出方案
- 请求级 trace id
- 指标监控
- 失败报警
- 调用成本统计

### 5.6 账号体系与权限

当前没有：

- 用户认证
- 登录态
- 权限控制
- 多端身份体系

### 5.7 隐私与上传策略

目前 `.env` 和密钥安全已经处理，但照片/视频上传仍未完整定义：

- 原图是否保存
- 保存时长
- 删除机制
- 上传介质

---

## 6. 当前最适合继续推进的方向

### 优先级 1

把“照片 -> 器械识别 -> 计划生成”打通。

参考文档：

- [PHOTO_TO_PLAN_TASKS.md](<D:/gym/PHOTO_TO_PLAN_TASKS.md:1>)

### 优先级 2

把 `encouragement` 也接入真实 LLM，并保留规则回退。

### 优先级 3

把 `workout_plans` 正式落库，形成“推荐 - 执行 - 复盘”的完整闭环。

### 优先级 4

补生产级观测能力：

- 结构化日志
- 限流
- 报警
- 成本统计

---

## 7. 当前项目成熟度判断

如果按阶段来判断：

- 后端原型：已完成
- 数据底座：已完成
- 核心规则推荐：已完成
- 节律玄学解释层：已完成
- 真实 LLM 接入：已完成基础版
- 多模态真实接入：未完成
- 照片驱动计划：未完成
- 上线级运维能力：部分完成

一句话总结：

**这个项目已经不是“概念原型”，而是一个具备规则推荐、数据库持久化、玄学节律解释和真实 LLM 输出能力的后端系统；当前最大的未完成块是“照片进入主链路”和“更完整的生产级稳态能力”。**

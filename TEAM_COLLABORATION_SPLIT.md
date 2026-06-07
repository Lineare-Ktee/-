# 两人协作分工清单 + 文件归属表

## 目标

本项目当前建议拆成两条并行开发线：

- A 线：核心训练决策链
- B 线：基础能力与支撑系统

这样拆分的原则是：

- A 负责“今天该怎么练”
- B 负责“系统怎样支撑这件事”
- 两边通过稳定的 `schema` 和 `service` 接口协作
- 尽量减少多人同时修改同一文件

---

## 分工总览

### A 负责：核心业务与训练决策

职责：

- 今日训练建议主流程
- 恢复评分逻辑
- 安全规则判断
- 训练计划生成逻辑
- 节律解释逻辑
- 鼓励文案逻辑
- 训练建议相关测试

一句话定义：

> A 负责把用户输入转成“今天该不该练、练什么、为什么这么练”。

### B 负责：基础设施、动作库与扩展能力

职责：

- 健康检查与应用基础配置
- 动作库维护与筛选
- 打卡记录与内存/数据库存储
- 多模态接口与 mock / 外部能力封装
- 天气服务封装
- 后续 PostgreSQL / Redis / Alembic 接入
- OpenAPI、运行配置、测试基础设施

一句话定义：

> B 负责把系统底座、数据支撑和外围能力搭稳。

---

## 文件归属表

## A 线主责文件

| 文件 | 归属 | 说明 |
|---|---|---|
| `app/api/v1/plans.py` | A | 今日训练建议接口入口 |
| `app/services/plan_service.py` | A | 训练建议主编排服务 |
| `app/engines/plan_engine.py` | A | 训练计划规则引擎 |
| `app/engines/recovery_engine.py` | A | 恢复状态计算 |
| `app/engines/safety_engine.py` | A | 安全规则判断 |
| `app/services/rhythm_service.py` | A | 节律解释逻辑 |
| `app/services/encouragement_service.py` | A | 鼓励反馈逻辑 |
| `app/schemas/plan.py` | A 主改，B 协同 | 今日训练建议相关请求/响应结构 |

## B 线主责文件

| 文件 | 归属 | 说明 |
|---|---|---|
| `app/main.py` | B | 应用入口、健康检查 |
| `app/core/config.py` | B | 配置管理 |
| `app/api/deps.py` | B 主改，A 协同 | 依赖注入装配 |
| `app/api/v1/workouts.py` | B | 打卡接口 |
| `app/api/v1/exercises.py` | B | 动作库接口 |
| `app/api/v1/multimodal.py` | B | 多模态接口 |
| `app/services/workout_service.py` | B | 打卡记录逻辑 |
| `app/services/exercise_service.py` | B | 动作库查询逻辑 |
| `app/services/weather_service.py` | B | 天气封装 |
| `app/services/multimodal_service.py` | B | 多模态服务编排 |
| `app/integrations/vision_client.py` | B | mock / 外部视觉能力封装 |
| `app/schemas/workout.py` | B | 打卡结构 |
| `app/schemas/exercise.py` | B | 动作库结构 |
| `app/schemas/multimodal.py` | B | 多模态结构 |
| `tests/conftest.py` | B | 测试基础设施 |

## 共同维护文件

| 文件 | 归属 | 说明 |
|---|---|---|
| `app/api/v1/router.py` | 共同，B 最终收口 | 统一路由注册 |
| `tests/test_api.py` | 共同，按接口分段维护 | 接口级回归测试 |
| `pyproject.toml` | 共同，B 主改 | 依赖与 pytest 配置 |
| `.env.example` | 共同，B 主改 | 环境变量示例 |
| `IMPLEMENTATION_PROGRESS.md` | 共同 | 开发进度同步 |
| `PROJECT_FRAMEWORK_CODE_SKELETON.md` | 共同参考，不直接频繁改 | 原始设计文档 |

---

## 接口边界约定

为了避免 A、B 互相阻塞，建议先固定下面几条边界。

### 1. A 不直接依赖数据库细节

约定：

- A 只能依赖 `schema`、`service interface`、`engine`
- A 不直接写数据库 session、SQL、缓存逻辑
- 后续训练历史接入时，由 B 提供查询接口，A 只消费结果

### 2. B 不改动核心决策规则

约定：

- B 可以提供天气、动作、历史、器械等输入
- B 不直接改 `safety_engine`、`recovery_engine`、`plan_engine` 的业务判断
- 如需变更训练规则，必须和 A 对齐

### 3. Schema 变更要先通知对方

重点文件：

- `app/schemas/plan.py`
- `app/schemas/workout.py`
- `app/schemas/exercise.py`
- `app/schemas/multimodal.py`

约定：

- 改请求/响应字段前先同步
- 字段重命名优先避免
- 如必须重命名，先改测试再改实现

### 4. `app/api/deps.py` 由 B 主收口

原因：

- 这是各模块装配点
- 很容易产生冲突
- 由 B 统一维护，A 只提出依赖需求

---

## 推荐并行开发顺序

### 第一阶段：可以立即并行

A 做：

- 完善 `plans/today` 的规则逻辑
- 补充分支测试：恢复差、极端天气、关闭节律模式
- 调整计划输出更贴近产品意图

B 做：

- 完善动作库到更规范的数据结构
- 完善 `workouts/checkin`
- 补齐 `multimodal` 的另外两个接口测试
- 优化配置、启动、测试体验

### 第二阶段：B 先行，A 跟进

B 先做：

- PostgreSQL 接入
- Alembic 初始化
- 训练记录持久化
- 天气服务真实接入

A 再做：

- 消费训练历史
- 把天气、历史、恢复联合进计划生成
- 优化节律解释与训练建议一致性

### 第三阶段：再次并行

A 做：

- LLM 接入训练建议/节律/鼓励生成
- 规则引擎回退策略

B 做：

- Vision / 多模态能力接入
- 对象存储
- 缓存与任务状态管理

---

## 测试分工建议

### A 负责的测试

- `plans/today` 的业务分支测试
- 恢复状态边界值测试
- 安全规则优先级测试
- 节律解释与训练建议一致性测试

### B 负责的测试

- `/health` 与 OpenAPI 可用性测试
- `exercises` 筛选测试
- `workouts/checkin` 存储与返回测试
- `multimodal` mock 接口测试
- 配置加载与依赖注入基础测试

### 共同维护的测试原则

- 谁改接口，谁补测试
- 先写失败测试，再补实现
- 所有改动最终都跑一次 `pytest -q`

---

## 每日协作建议

建议每天同步 3 件事：

1. 今天会改哪些文件
2. 有没有改 schema / 接口
3. 当前是否阻塞别人

推荐约定：

- A 修改前先看 `app/api/deps.py` 是否会受影响
- B 修改前先看 `app/schemas/plan.py` 是否会影响 `plans/today`
- 每次合并前都更新一次 `IMPLEMENTATION_PROGRESS.md`

---

## 当前阶段最合适的拆法

如果你们现在就开始分工，我建议这样落地：

### A 本周任务

- 强化 [app/services/plan_service.py](<D:/gym/app/services/plan_service.py:1>)
- 强化 [app/engines/plan_engine.py](<D:/gym/app/engines/plan_engine.py:1>)
- 强化 [app/engines/recovery_engine.py](<D:/gym/app/engines/recovery_engine.py:1>)
- 强化 [app/engines/safety_engine.py](<D:/gym/app/engines/safety_engine.py:1>)
- 新增训练建议业务测试

### B 本周任务

- 强化 [app/services/exercise_service.py](<D:/gym/app/services/exercise_service.py:1>)
- 强化 [app/services/workout_service.py](<D:/gym/app/services/workout_service.py:1>)
- 强化 [app/api/deps.py](<D:/gym/app/api/deps.py:1>)
- 补齐多模态另外两个接口测试
- 准备 PostgreSQL / Alembic 接入骨架

---

## 不建议的拆法

以下拆法不推荐：

- 按“前后端”拆：现在还没有前端，后端内部反而会互相抢文件
- 按“接口数量”均分：会把同一条业务链拆碎，责任不清
- 按“模型/服务/路由”分层拆：会导致两个人频繁同时改同一需求的多个文件

---

## 结论

最推荐的两人拆法是：

- A：训练建议核心链路
- B：系统支撑与扩展能力

这个拆法最符合当前项目结构，也最方便后续继续扩展到数据库、天气、LLM 和多模态。

# Photo To Plan Tasks

## 目标

本任务的目标是打通一条最小可交付链路：

`用户提供照片 -> 识别训练环境/器械 -> 把识别结果接入 plans/today -> 输出更贴近现场条件的训练计划`

当前阶段明确不做：

- 复杂体态分析
- 医疗/康复判断
- 姿势矫正型照片诊断
- 基于外形的高风险推断

换句话说，这一阶段只做“环境理解 + 器械识别 + 计划接线”。

---

## 范围说明

当前项目已经有多模态骨架，但还没有真正把照片分析结果接入训练计划主链路。

现有基础：

- [app/api/v1/multimodal.py](<D:/gym/app/api/v1/multimodal.py:1>)
- [app/schemas/multimodal.py](<D:/gym/app/schemas/multimodal.py:1>)
- [app/services/multimodal_service.py](<D:/gym/app/services/multimodal_service.py:1>)
- [app/integrations/vision_client.py](<D:/gym/app/integrations/vision_client.py:1>)
- [app/services/plan_service.py](<D:/gym/app/services/plan_service.py:1>)
- [app/engines/plan_engine.py](<D:/gym/app/engines/plan_engine.py:1>)

当前问题：

- 照片分析还是 mock
- 分析结果没有进入 `plans/today`
- 训练计划不会因为照片变化而变化

---

## 任务总表

| 模块 | 当前状态 | 需要完成的工作 | 主要文件 | 完成标准 |
|---|---|---|---|---|
| 照片输入入口 | 仅支持多模态 mock 请求 | 明确照片输入形式，建议先保留 `image_url` | [app/api/v1/multimodal.py](<D:/gym/app/api/v1/multimodal.py:1>), [app/schemas/multimodal.py](<D:/gym/app/schemas/multimodal.py:1>) | 能稳定接收训练环境照片 |
| 环境分析结果 schema | 没有计划生成专用结构 | 新增“照片分析结果”结构，至少包含 `equipment`, `confidence`, `environment_summary`, `equipment_override` | [app/schemas/multimodal.py](<D:/gym/app/schemas/multimodal.py:1>), [app/schemas/plan.py](<D:/gym/app/schemas/plan.py:1>) | 分析结果可结构化传给计划生成 |
| 真实器械识别 | 当前 `VisionClient` 为 mock | 替换 [app/integrations/vision_client.py](<D:/gym/app/integrations/vision_client.py:1>) 的 mock 器械识别逻辑 | [app/integrations/vision_client.py](<D:/gym/app/integrations/vision_client.py:1>) | 能从照片输出结构化器械列表 |
| 多模态服务编排 | 只透传 mock | 增加“照片分析 -> 计划输入”转换逻辑 | [app/services/multimodal_service.py](<D:/gym/app/services/multimodal_service.py:1>) | 服务层能返回计划系统可直接消费的结果 |
| 计划请求扩展 | `plans/today` 不接受照片分析结果 | 为 `TodayPlanRequest` 增加照片分析结果入口，或增加专门的“先分析再生成”调用流程 | [app/schemas/plan.py](<D:/gym/app/schemas/plan.py:1>), [app/services/plan_service.py](<D:/gym/app/services/plan_service.py:1>) | `plans/today` 可消费照片分析 |
| 推荐逻辑接线 | 只看恢复/天气/历史/手动器械覆盖 | 把 `equipment_override` 改为可来自照片识别结果 | [app/services/plan_service.py](<D:/gym/app/services/plan_service.py:1>), [app/engines/plan_engine.py](<D:/gym/app/engines/plan_engine.py:1>) | 照片识别结果会真实改变动作选择 |
| 输出解释 | 当前计划解释不体现照片来源 | 在计划或节律解释里体现“基于当前环境识别到的器械” | [app/services/plan_service.py](<D:/gym/app/services/plan_service.py:1>), [app/services/rhythm_service.py](<D:/gym/app/services/rhythm_service.py:1>) | 用户能知道计划为何贴合当前环境 |
| 失败回退 | 没有正式回退设计 | 照片分析失败时回退到普通 `plans/today` 逻辑 | [app/services/plan_service.py](<D:/gym/app/services/plan_service.py:1>), [app/services/multimodal_service.py](<D:/gym/app/services/multimodal_service.py:1>) | 视觉分析失败不阻断主链路 |
| 隐私策略 | 还没明确 | 先约定默认不落库存图，只传 URL 或临时使用分析结果 | README、后续隐私说明 | 不会默认长期存储用户照片 |
| 测试 | 目前没有“照片影响计划”的端到端测试 | 补从照片分析到计划变化的测试 | `tests/` 下新增 photo-to-plan 相关测试 | 能证明照片输入确实影响计划 |

---

## 推荐实现顺序

### 第一步：先定义照片分析结果结构

目标：

- 让视觉输出先变成稳定 schema
- 不直接把视觉原始结果塞进 `PlanEngine`

建议新增字段：

- `equipment`
- `confidence`
- `environment_summary`
- `equipment_override`

优先文件：

- [app/schemas/multimodal.py](<D:/gym/app/schemas/multimodal.py:1>)
- [app/schemas/plan.py](<D:/gym/app/schemas/plan.py:1>)

---

### 第二步：让多模态服务输出计划可消费结果

目标：

- 把“器械识别结果”转换成 `PlanService` 能直接使用的字段

优先文件：

- [app/services/multimodal_service.py](<D:/gym/app/services/multimodal_service.py:1>)
- [app/integrations/vision_client.py](<D:/gym/app/integrations/vision_client.py:1>)

建议做法：

- 输出标准器械名列表
- 同时输出 `equipment_override`

---

### 第三步：接回 `plans/today`

目标：

- 让计划生成逻辑优先使用照片识别出的器械环境

优先文件：

- [app/services/plan_service.py](<D:/gym/app/services/plan_service.py:1>)
- [app/engines/plan_engine.py](<D:/gym/app/engines/plan_engine.py:1>)

建议逻辑：

- 如果请求中有照片分析结果，优先使用照片的 `equipment_override`
- 如果没有，则回退到手动 `equipment_override`
- 如果两者都没有，则继续走默认器械逻辑

---

### 第四步：补解释层

目标：

- 让用户知道“为什么这次计划和照片有关”

可选位置：

- `TodayPlanResponse.title`
- `rhythm.explanation`
- 单独增加 `environment_reason`

建议至少做到：

- 输出一句类似“根据当前识别到的哑铃与徒手空间，优先安排腿部/胸部基础训练”

---

### 第五步：补测试

目标：

- 锁住“照片输入真的影响计划输出”这件事

建议测试文件：

- `tests/test_photo_to_plan_flow.py`

至少覆盖：

- 照片识别为 `["dumbbell"]` 时，计划走哑铃动作
- 照片识别为 `["bodyweight"]` 时，计划走徒手动作
- 照片识别失败时，回退到普通逻辑
- API 层能完整走通“照片 -> 分析 -> 计划”

---

## 最小可交付版本

本阶段只要求做到以下 5 件事：

1. 保留 `image_url` 作为照片输入方式
2. 识别照片中的器械并输出结构化结果
3. 把器械识别结果转成 `equipment_override`
4. 让 `plans/today` 消费该结果
5. 补一条端到端测试链路

只要这 5 件完成，就已经能实现：

`给一张训练环境照片 -> 识别当前器械 -> 生成更贴近现场条件的训练计划`

---

## 当前阶段明确不做

以下内容不在本任务范围内：

- 基于照片判断伤病
- 基于照片判断肥胖/体脂/身体健康风险
- 精细体态评估
- 基于自拍直接推荐训练负重
- 复杂动作矫正

这些能力以后如需接入，必须单独立项，并加更严格的安全和合规边界。

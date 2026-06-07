# Rhythm Engine 可开发任务清单

## 目标

把当前提纲版节律方案落成一套可开发、可测试、可迭代的后端能力，让 `plans/today` 的节律文案不再只是固定模板，而是能够真正消费：

- 恢复状态
- 训练历史
- 天气条件
- 训练目标与推荐结果

最终目标是形成一条稳定链路：

`输入数据 -> 节律上下文 -> 标签/评分 -> 模板选择 -> 节律文案输出`

---

## 当前现状

当前仓库已经有这些基础：

- [app/services/rhythm_service.py](<D:/gym/app/services/rhythm_service.py:1>) 已有基础文案模板
- [app/services/plan_service.py](<D:/gym/app/services/plan_service.py:1>) 已串联天气、恢复、历史、计划生成
- [app/services/workout_history_service.py](<D:/gym/app/services/workout_history_service.py:1>) 已能汇总最近 7 天肌群训练次数
- [app/services/weather_service.py](<D:/gym/app/services/weather_service.py:1>) 已有 mock 天气结构
- [app/engines/plan_engine.py](<D:/gym/app/engines/plan_engine.py:1>) 已能根据历史调整推荐肌群

当前主要缺口：

- 节律方案文档还是提纲
- 没有统一的节律上下文对象
- 没有显式节律标签/评分层
- 没有映射配置层
- 没有系统化模板库
- 没有节律专项测试

---

## 推荐开发顺序

1. 先补策略文档和结构定义
2. 再补节律上下文构建层
3. 再补评分/标签层
4. 再补模板库和文案服务
5. 最后补测试和 API 联调

---

## 任务 1：扩写节律策略文档

### 目标

把提纲版 [rhythm_engine_strategy.md](<C:/Users/Lenovo/Downloads/rhythm_engine_strategy.md:1>) 扩写成可执行规范。

### 要补的内容

- 输入字段定义
- 中间状态定义
- 训练日/休息日分支
- 模板分类规则
- 冲突优先级
- 禁用表达与风格约束
- `yi / ji / explanation` 的产出规则

### 建议产物

- 一版正式策略文档
- 一份字段到文案规则的映射说明

### 完成标准

- 工程侧看到文档后可以直接开始编码
- 不需要再依赖口头解释

---

## 任务 2：补节律输出结构

### 目标

让节律输出不仅能给用户看，也能给开发和调试使用。

### 优先修改文件

- [app/schemas/plan.py](<D:/gym/app/schemas/plan.py:1>)

### 建议新增字段

- `theme`
- `source_tags`
- `risk_level`
- `style_version`
- `debug_reason`

### 说明

如果暂时不想把调试字段暴露给前端，也可以先只在内部对象里保留，后续再决定是否进入响应 schema。

### 先补测试

- 新建 `tests/test_rhythm_schema.py`
- 校验新增节律输出结构是否兼容训练日和休息日场景

### 完成标准

- 节律输出结构能承载后续模板选择依据

---

## 任务 3：新增节律上下文构建层

### 目标

把分散在 `PlanService` 里的恢复、天气、历史、训练结果整理成一个统一的节律输入对象。

### 建议新增文件

- `app/services/rhythm_context_service.py`

### 可能需要改动的文件

- [app/services/plan_service.py](<D:/gym/app/services/plan_service.py:1>)
- [app/schemas/plan.py](<D:/gym/app/schemas/plan.py:1>) 或新增专用 schema 文件

### 建议上下文字段

- `should_train`
- `recovery_level`
- `recovery_score`
- `weather_condition`
- `extreme_weather`
- `temperature`
- `air_quality`
- `target_group`
- `workout_intensity`
- `workout_duration`
- `recent_muscle_group_counts`
- `recent_total_completed_records`
- `continuous_training_days`
- `history_bias`

### 先补测试

- 新建 `tests/test_rhythm_context_service.py`
- 覆盖训练日
- 覆盖休息日
- 覆盖历史偏科
- 覆盖天气不佳

### 完成标准

- `RhythmService` 不再直接消费零散参数，而是消费统一上下文

---

## 任务 4：扩充训练历史摘要

### 目标

让文案和节律判断拿到更像“真实教练会关心的数据”。

### 优先修改文件

- [app/services/workout_history_service.py](<D:/gym/app/services/workout_history_service.py:1>)

### 建议新增摘要字段

- `continuous_training_days`
- `last_training_date`
- `recent_total_sets`
- `recent_total_completed_records`
- `recent_high_effort_count`
- `dominant_muscle_groups`
- `recovery_pressure`

### 先补测试

- 更新或扩展 [tests/test_workout_history_service.py](<D:/gym/tests/test_workout_history_service.py:1>)
- 覆盖无历史记录
- 覆盖连续训练
- 覆盖高强度频繁训练

### 完成标准

- 节律层能区分“偶尔练一下”和“连续多天高负荷训练”

---

## 任务 5：扩充天气结构

### 目标

把当前粗粒度天气 mock 扩成适合节律和文案判断的结构。

### 优先修改文件

- [app/services/weather_service.py](<D:/gym/app/services/weather_service.py:1>)

### 建议新增字段

- `weather_tag`
- `outdoor_friendly`
- `heat_risk`
- `humidity_level`
- `rain_risk`
- `air_quality_level`

### 先补测试

- 更新 [tests/test_weather_service.py](<D:/gym/tests/test_weather_service.py:1>)
- 校验新增字段始终存在
- 校验极端天气与普通天气结构一致

### 完成标准

- 天气服务输出可以直接进入节律上下文，不需要额外猜测

---

## 任务 6：新增节律标签/评分层

### 目标

把“今天更适合稳练、恢复、推进、保守”这类判断显式化，不要把逻辑散落在文案模板里。

### 建议新增文件

- `app/engines/rhythm_signal_engine.py`

### 输入

- 节律上下文对象

### 输出建议

- `theme`
- `risk_level`
- `training_bias`
- `recovery_bias`
- `progression_bias`
- `history_bias`
- `weather_bias`
- `source_tags`

### 先补测试

- 新建 `tests/test_rhythm_signal_engine.py`
- 覆盖恢复良好
- 覆盖恢复不足
- 覆盖连续训练
- 覆盖天气压制
- 覆盖休息分支

### 完成标准

- 文案模板不再自己推导状态，而是消费一个稳定标签结果

---

## 任务 7：建立节律映射配置层

### 目标

把“五行/节气/周易/紫微/星宿”等策略映射从口头概念变成可读取配置。

### 建议新增文件

- `app/data/rhythm_mappings.py`

如果后续配置很多，也可以拆成：

- `app/data/rhythm/five_elements.py`
- `app/data/rhythm/solar_terms.py`
- `app/data/rhythm/themes.py`

### 配置内容建议

- 肌群到五行映射
- 训练主题到节律主题映射
- 天气标签到文案语气映射
- 恢复状态到禁忌项映射
- 历史负荷到提醒语映射

### 先补测试

- 新建 `tests/test_rhythm_mappings.py`
- 校验关键映射是否存在
- 校验映射项命名是否稳定

### 完成标准

- 文案系统能通过配置驱动扩展，而不是继续堆硬编码

---

## 任务 8：升级文案模板库

### 目标

让 `RhythmService` 从“少量固定文案”升级成“按标签选择模板”。

### 优先修改文件

- [app/services/rhythm_service.py](<D:/gym/app/services/rhythm_service.py:1>)

### 建议新增内部结构

- 训练日模板集
- 休息日模板集
- 恢复不足模板集
- 推进训练模板集
- 历史负荷提醒模板集
- 天气影响模板集

### 建议文案拆分方式

- `yi` 负责行动建议
- `ji` 负责禁忌提醒
- `explanation` 负责完整解释

### 先补测试

- 新建 `tests/test_rhythm_service.py`
- 校验训练日模板输出
- 校验休息日模板输出
- 校验历史负荷影响文案
- 校验天气影响文案
- 校验恢复差时不会输出过度激进语句

### 完成标准

- 文案内容和推荐逻辑一致
- 不同场景输出有明显差异

---

## 任务 9：把节律链路接回 PlanService

### 目标

把新的节律上下文、标签结果、模板输出接回 `plans/today` 主流程。

### 优先修改文件

- [app/services/plan_service.py](<D:/gym/app/services/plan_service.py:1>)
- [app/api/deps.py](<D:/gym/app/api/deps.py:1>)

### 推荐流程

1. 计算恢复状态
2. 查询天气
3. 查询训练历史
4. 生成训练决策
5. 生成训练计划
6. 构建节律上下文
7. 生成节律标签
8. 生成节律文案
9. 返回完整响应

### 先补测试

- 更新 [tests/test_plan_service.py](<D:/gym/tests/test_plan_service.py:1>)
- 覆盖训练日完整节律链路
- 覆盖休息日完整节律链路
- 覆盖 `rhythm_mode=False`

### 完成标准

- 节律生成成为正式业务链路的一部分，不再是附属模板调用

---

## 任务 10：补接口级回归测试

### 目标

确保 `plans/today` 在不同输入下能稳定输出符合策略的节律结果。

### 优先修改文件

- [tests/test_api.py](<D:/gym/tests/test_api.py:1>)

### 建议新增用例

- 恢复良好时输出推进型节律
- 恢复一般时输出稳练型节律
- 高酸痛时输出恢复型节律
- 连续多天训练时输出负荷提醒
- 近期某肌群练太多时解释文案体现“轮换”
- 天气不佳时文案体现保守建议
- 关闭 `rhythm_mode` 时不返回节律字段

### 完成标准

- API 层能锁住关键节律场景，避免后续回归

---

## 推荐实施节奏

### 第一阶段：先把结构补齐

- 任务 1
- 任务 2
- 任务 3

### 第二阶段：把输入做厚

- 任务 4
- 任务 5
- 任务 7

### 第三阶段：把文案引擎做起来

- 任务 6
- 任务 8
- 任务 9

### 第四阶段：补回归网

- 任务 10

---

## 最小可交付版本

如果想先做一版能上线试运行的最小版本，建议优先做：

1. 任务 2：节律输出结构
2. 任务 3：节律上下文构建层
3. 任务 4：训练历史摘要扩充
4. 任务 6：节律标签/评分层
5. 任务 8：升级 `RhythmService`
6. 任务 9：接回 `PlanService`
7. 任务 10：补 API 回归测试

这套做完后，即使五行/节气等文化映射还只是简化版，系统也已经具备“结构完整、文案有上下文、逻辑可测试”的节律引擎雏形。

# 场馆风水计划 Schema 与数据流

## 1. 目标

`场馆风水` 的职责不是改写 `今日计划`，而是在不影响原计划的前提下，基于场馆现场情况生成一份**独立的场馆版计划**。

这份场馆版计划需要和 `今日计划` 一样完整，至少包含：
- `今日宜`
- `训练内容`
- `节律`
- `鼓励语`

同时满足以下约束：
- 原始 `今日计划` 不回写、不覆盖、不重置
- 场馆版计划只服务于 `场馆风水` 页面
- 页面上不显示“与原计划的差异说明”
- 场馆版计划可以和原计划**略微不同**，也可以在器械冲突明显时**完全不同**
- 但它仍然必须遵守“一天只练一个主部位”的科学硬约束

## 2. 设计原则

### 2.1 两套计划，互不污染

- `今日计划`：主计划，独立生成，独立展示
- `场馆版计划`：在 `场馆风水` 页面生成，只做现场适配

### 2.2 科学做硬约束，玄学做软排序

- 科学负责：
  - 同一部位至少间隔 2 天
  - 胸 / 背 / 腿等大肌群每周频率控制
  - 恢复差时自动降载或转休息
  - 场馆器械不可用时做替代
- 玄学负责：
  - 今天更偏进还是偏守
  - 哪个部位更顺气
  - 主文案怎么起势、怎么收束

### 2.3 不显示差异说明，但保留内部调整等级

前端页面不需要展示“比原计划多了什么、少了什么”的差异说明。  
但为了内部调试和策略回放，可以保留一个**内部字段**：
- `adjustment_level`: `same` / `slight` / `different`

这个字段只用于逻辑决策和日志，不作为页面文案展示。

## 3. 公共返回结构

建议把 `场馆风水` 的返回结果拆成两层：

### 3.1 场馆评估结果 `VenueAssessmentResult`

这层描述“现场是什么样”，不描述“今天怎么练”。

建议字段：
- `equipment`: `list[str]`
  - 原始识别到的器械列表
- `available_equipment`: `list[str]`
  - 当前可优先使用的器械
- `occupied_equipment`: `list[str]`
  - 当前判断为被占用的器械
- `uncertain_equipment`: `list[str]`
  - 状态不确定的器械
- `fallback_equipment`: `list[str]`
  - 可替代器械或徒手方案
- `equipment_confidence`: `float`
  - 场馆判断置信度
- `venue_note`: `str | None`
  - 用户输入的现场补充
- `environment_summary`: `str | None`
  - 图像或规则模型生成的环境摘要
- `venue_recommendation`: `str | None`
  - 面向用户的场馆建议
- `scene_tag`: `clear` / `crowded` / `uncertain` / `blocked`
  - 场馆状态标签
- `source_mode`: `image` / `note` / `image+note`
  - 本次判断的输入方式

### 3.2 场馆版计划 `VenuePlanOutput`

这层描述“今天在这个场馆里具体怎么练”。

建议字段：
- `title: str`
  - 场馆版计划标题
- `main_copy: str | None`
  - 场馆版主文案，完整展示 `今日宜` 风格
- `main_copy_tone: str | None`
  - 主文案语气标签
- `decision: DecisionOutput`
  - 是否训练、为什么训练
- `rhythm: RhythmOutput | None`
  - 节律文案
- `workout: WorkoutOutput | None`
  - 训练内容
- `safety_notes: list[str]`
  - 场馆版安全提示
- `encouragement: str`
  - 鼓励语
- `venue_recommendation: str | None`
  - 场馆建议摘要
- `venue_status: str`
  - 例如 `clear` / `crowded` / `blocked`
- `adjustment_level: str`
  - `same` / `slight` / `different`
  - 仅内部与调试使用，不在页面显示
- `source_tags: list[str]`
  - 记录本次调整使用了哪些信号

### 3.3 场馆风水总响应 `VenueFengshuiResponse`

建议返回一个包裹结构，前端一次就能拿到“现场判断 + 场馆版计划”：

- `assessment: VenueAssessmentResult`
- `plan: VenuePlanOutput`

这样 `场馆风水` 页面可以同时渲染：
- 场馆结论
- 场馆版 `今日宜`
- 场馆版 `训练内容`
- 场馆版 `节律`

## 4. 内部上下文结构

真正驱动生成逻辑的，不是前端传过来的零散字段，而是一个内部上下文对象：

### `VenuePlanContext`

建议字段：
- `user_id`
- `base_today_plan`
  - 原始今日计划快照
- `assessment`
  - 场馆评估结果
- `weather`
- `recovery`
- `history_summary`
- `manual_state`
- `target_group`
- `candidate_groups`
- `blocked_groups`
- `adjustment_level`
- `venue_mode`
  - 用于标记当前是场馆版，而不是普通今日计划

这个上下文对象只在后端服务链路内部流转，不直接暴露给前端。

## 5. 数据流

```mermaid
flowchart TD
    A["前端 场馆风水 页"] --> B["提交图片 URL / 现场文字"]
    B --> C["POST /api/v1/multimodal/venue-fengshui"]
    C --> D["MultimodalService.assess_venue_fengshui"]
    D --> E["VenueAssessmentResult"]
    E --> F["VenuePlanService.build_context"]
    F --> G["PlanService / PlanEngine 生成 base_today_plan"]
    G --> H["VenuePlanEngine / VenueAdapter"]
    H --> I["VenuePlanOutput"]
    E --> J["VenueFengshuiResponse"]
    I --> J
    J --> K["前端 场馆风水 页面渲染"]
```

### 5.1 输入阶段

`场馆风水` 页面允许：
- 只上传图片
- 只写现场文字
- 图片 + 文字一起提交

约束：
- 图片和文字都为空时应直接报错
- 图片失效时，如果文字有效，仍可生成场馆版计划
- 文字只是辅助信号，不应覆盖可验证的器械状态

### 5.2 评估阶段

先生成 `VenueAssessmentResult`，只回答“现场发生了什么”：
- 哪些器械可用
- 哪些器械被占用
- 哪些器械状态不确定
- 现场建议是什么

这一步不决定今天练什么。

### 5.3 基线计划阶段

后端再生成一份**原始今日计划快照**，作为场馆版计划的基底：
- 主部位
- 主文案风格
- 节律
- 训练内容

这份基线计划可以：
- 复用 `PlanService.generate_today_plan`
- 或复用 `PlanEngine` 的内部构建能力

关键点是：
- 基线计划只作为输入，不作为最终展示给 `场馆风水` 页的唯一结果
- `今日计划` 页面依然独立按自己的流程生成

### 5.4 场馆适配阶段

`VenuePlanEngine` 或 `VenuePlanService` 基于：
- 基线计划
- 场馆评估
- 恢复状态
- 历史训练
- 天气

生成一份新的 `VenuePlanOutput`。

适配原则：
- 优先保持原主部位不变
- 如果器械可用，只做 `same` 或 `slight` 级别调整
- 如果器械不可用或现场阻塞严重，才升级到 `different`
- 仍然保持一天只练一个主部位

### 5.5 前端渲染阶段

前端只负责展示：
- `assessment`
- `plan`

不负责把场馆版计划写回 `今日计划`。

## 6. 调整等级规则

### `same`

含义：
- 原计划主部位不变
- 器械和动作只做轻微替换

典型场景：
- 目标器械可用
- 现场并不拥挤

### `slight`

含义：
- 主部位不变
- 主文案和节律会根据现场再润一层
- 动作顺序或器械做小幅调整

典型场景：
- 目标器械被部分占用
- 但同部位仍有替代动作可做

### `different`

含义：
- 原主部位在现场条件下不适合继续执行
- 切到一个仍符合科学硬约束的备选主部位

典型场景：
- 目标器械全被占
- 同部位替代动作不够顺
- 但系统仍能找到合规候选

## 7. 与现有模块的关系

### 7.1 `TodayPlanResponse`

保持不变，继续作为 `今日计划` 页唯一来源。

### 7.2 `VenueFengshuiResponse`

新增，专门服务于 `场馆风水` 页。

### 7.3 `PhotoAnalysisResult`

如果后续不再需要 `照片分析` 这个独立页面，它可以只作为内部兼容结构保留，或者逐步让位给新的 `VenueAssessmentResult`。

### 7.4 `PlanService`

保持原 `今日计划` 流程不变。  
场馆版计划建议单独走 `VenuePlanService`，避免把两条逻辑揉在一起。

## 8. 推荐的实现落点

### 新增 schema

建议新增一个专门文件：
- `app/schemas/venue.py`

其中放：
- `VenueAssessmentResult`
- `VenuePlanContext`
- `VenuePlanOutput`
- `VenueFengshuiResponse`

### 新增 service

建议新增：
- `app/services/venue_plan_service.py`

职责：
- 组装上下文
- 生成基线计划
- 应用场馆适配
- 返回 `VenueFengshuiResponse`

### 更新 multimodal service

`MultimodalService.assess_venue_fengshui` 继续负责：
- 解析图片 / 文字
- 输出 `VenueAssessmentResult`

它不要直接承担完整计划生成职责。

### 更新 API

建议保留当前路由名：
- `POST /api/v1/multimodal/venue-fengshui`

但把响应体从“单纯识别结果”升级为“场馆评估 + 场馆版计划”的组合响应。

## 9. 回退策略

- 没有图片、也没有文字：直接报错
- 有图片但识别失败：如果有文字补充，仍可生成
- 现场判断不明确：按 `uncertain` 或 `same` 级别处理
- 场馆适配失败：返回原始基线计划中的安全版本，而不是中断

## 10. 页面呈现建议

`场馆风水` 页面建议只显示两块核心内容：
- 场馆结论
- 场馆版今日宜 + 训练内容

不显示：
- 与原计划的差异说明
- 原计划本体

这样用户会更容易理解：
- `今日计划` 是主计划
- `场馆风水` 是现场适配版


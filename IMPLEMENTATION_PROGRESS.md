# FastAPI 搭建进度

## 当前状态

- [x] 明确 Phase 1 范围：仅后端，先不接数据库和真实 AI/天气
- [x] 建立 Python 项目配置
- [x] 建立进度跟踪文档
- [x] 编写失败测试
- [x] 实现 FastAPI 项目骨架
- [x] 实现核心接口与 mock 服务
- [x] 运行测试并修正问题

## 进度日志

### 2026-06-06

- 初始化项目配置文件 `pyproject.toml`、`README.md`、`.env.example`
- 创建本进度文档，后续会持续追加测试与实现进度
- 新增 `tests/test_api.py`，覆盖 `/health`、`/api/v1/plans/today`、`/api/v1/workouts/checkin`、`/api/v1/exercises`、`/api/v1/multimodal/equipment-detect`
- 首轮测试已执行，当前失败原因：`ModuleNotFoundError: No module named 'app'`，说明测试已经正确卡在“应用尚未实现”
- 已完成 Phase 1 FastAPI 骨架：`app/main.py`、`app/api`、`app/schemas`、`app/services`、`app/engines`、`app/integrations`
- 已实现 `/health`、`/api/v1/plans/today`、`/api/v1/workouts/checkin`、`/api/v1/exercises`、`/api/v1/multimodal/*` 的 mock 版本
- 已补充 `tests/conftest.py` 解决 pytest 导入根路径问题
- 测试结果：`pytest -q` 通过 `5` 个测试；额外验证 `/health` 返回 `200`，`/openapi.json` 返回 `200`
- 新增规则层与服务层测试：`tests/test_recovery_engine.py`、`tests/test_safety_engine.py`、`tests/test_plan_engine.py`、`tests/test_plan_service.py`、`tests/test_workout_service.py`、`tests/test_weather_service.py`
- 扩充接口测试：为 `plans/today` 的休息分支、关闭节律分支，以及 `multimodal/body-goal`、`multimodal/form-check` 增加覆盖
- 数据库模块已从占位升级为真实骨架：引入 `SQLAlchemy` 与 `Alembic`，实现 `app/db/session.py`、`app/models/base.py`、`app/models/user.py`、`app/models/workout.py`、`app/models/exercise.py`
- 新增数据库测试：`tests/test_database_module.py`，验证 SQLite 建表、Session 获取、User/WorkoutPlan/WorkoutRecord 持久化
- 当前完整测试结果：`pytest -q` 通过 `35` 个测试
- `WorkoutService` 已切换为数据库版：`app/services/workout_service.py` 通过 SQLAlchemy `Session` 写入 `workout_records`
- `app/api/deps.py` 已改为为 `WorkoutService` 注入数据库会话，不再使用内存单例
- `app/main.py` 已在应用创建时自动建表，确保本地启动和测试环境都能直接使用数据库底座
- 额外接口验证：`POST /api/v1/workouts/checkin` 返回 `200`，并返回数据库版 `saved_count`
- 默认数据库已切换为 PostgreSQL：`app/core/config.py`、`.env.example`、`alembic.ini` 已统一改为 `postgresql+psycopg://...`
- 新增 PostgreSQL 驱动依赖：`psycopg[binary]`
- 新增本地数据库启动文件：`docker-compose.yml`，可直接启动 `postgres:16`
- 测试环境已隔离到 SQLite：`tests/conftest.py` 会覆盖 `DATABASE_URL`，确保自动化测试不依赖本地 Postgres
- 新增配置验证测试：`tests/test_postgres_configuration.py`
- 真实 PostgreSQL 连通验证已通过：`docker compose up -d postgres` 后，项目代码已成功建表并写入 `users` 测试记录
- `ExerciseService` 已切换为数据库版：通过 `Session` 查询 `exercises` 表，并在空库时自动 seed 20 条基础动作数据
- 已新增基础动作种子数据与 seed 逻辑：`app/data/exercise_catalog.py`、`app/db/seed.py`
- 已新增初始 Alembic migration：`alembic/versions/20260606_2200_initial_schema.py`
- 已验证 Alembic 在真实 PostgreSQL 新库上执行 `upgrade head` 后成功创建 `alembic_version`、`exercises`、`users`、`workout_plans`、`workout_records`
- `plans/today` 已接入训练历史查询：新增 `app/services/workout_history_service.py`，按最近 7 天 `workout_records` 汇总训练肌群
- `WorkoutService` 写入打卡时已解析并保存真实 `muscle_group`，训练历史可直接参与推荐
- `PlanService` 与 `PlanEngine` 已接入训练历史摘要：近期胸/背训练过多时，推荐会优先转向腿部等更少训练的肌群
- 已新增训练历史相关测试：`tests/test_workout_history_service.py`，以及 `PlanService` / API 的历史影响用例
- 当前完整测试结果：`pytest -q` 通过 `44` 个测试
- 节律链路已推进到最小可交付版本：新增 `RhythmContext` 与 `RhythmContextService`，节律文案开始正式消费恢复状态、训练历史和天气标签
- `RhythmOutput` 已扩展为结构化输出：新增 `theme`、`risk_level`、`source_tags`、`style_version`，便于前端展示与后续调试
- `WorkoutHistoryService` 已扩展摘要字段：新增连续训练天数、最近一次训练日期、高主观强度次数、主导训练肌群
- `WeatherService` 已扩展节律友好字段：新增 `weather_tag`、`heat_risk`、`humidity_level`、`rain_risk`、`outdoor_friendly`、`air_quality_level`
- `RhythmService` 已从固定模板升级为上下文驱动版本：能够体现近期肌群轮换、连续训练负荷提醒和闷热天气下的保守建议
- `PlanService` 已接入新的节律上下文构建流程，训练日和休息日都通过上下文对象生成节律输出
- 已新增节律专项测试：`tests/test_rhythm_service.py`，并扩展 `WeatherService`、`WorkoutHistoryService`、`PlanService`、API 的节律回归覆盖
- 当前完整测试结果：`pytest` 通过 `50` 个测试
- 已将 `rhythm_engine_strategy.md` 从提纲扩写为正式策略正文，明确节律引擎目标、输入结构、中间标签、五行/节气/主题映射、冲突优先级和测试要求
- 已新增节律配置层：`app/data/rhythm_mappings.py`，集中管理 `GROUP_LABELS`、`FIVE_ELEMENT_BY_GROUP`、`THEME_PROFILES`、`WEATHER_TONE_HINTS`、`SOLAR_TERM_PROFILES`
- `RhythmContext` 已新增五行与节气字段，`RhythmContextService` 现可根据目标肌群和日期推导 `five_element`、`solar_term`、`solar_term_guidance`
- `RhythmService` 已开始消费配置层，不再只靠内部硬编码；训练日文案现可体现主题、五行语义和节气节奏提示
- 已新增节律映射测试与上下文测试：`tests/test_rhythm_mappings.py`、`tests/test_rhythm_context_service.py`
- 当前完整测试结果：`pytest` 通过 `54` 个测试
- 节气映射已从代表性窗口扩展为固定日期窗口版二十四节气：`小寒` 到 `冬至` 共 24 项，统一收敛在 `app/data/rhythm_mappings.py`
- `get_solar_term_profile()` 已支持年末回绕逻辑，`冬至 -> 小寒 -> 大寒` 的时间段取值更自然
- 已新增二十四节气边界测试，覆盖 `立春`、`雨水`、`春分`、`小满`、`处暑`、`小雪` 等关键日期
- 策略文档 `rhythm_engine_strategy.md` 已同步更新为二十四节气版本，文档与代码口径一致
- 当前完整测试结果：`pytest` 通过 `55` 个测试
- 已实现周易映射配置：`app/data/rhythm_mappings.py` 新增 `ZHOUYI_BY_THEME`，将训练主题映射到 `渐卦 / 艮卦 / 复卦 / 坤卦`
- 已实现多玄学信号融合规则：新增 `app/engines/mystic_signal_engine.py`，统一融合恢复、历史、天气、五行、节气、周易信号
- `RhythmContext` 已扩展周易字段：包含 `zhouyi_hexagram_name`、`zhouyi_hexagram_slug`、`zhouyi_hexagram_symbol`、`zhouyi_guidance`
- `RhythmContextService` 现已在构建上下文时写入周易信息，`RhythmService` 也已改为消费融合后的玄学信号而非只靠局部判断
- 已新增 LLM 专用玄学 prompt 层：`app/services/rhythm_prompt_service.py`，可基于统一玄学上下文生成结构化 prompt
- 已明确丢弃紫微映射和健身星宿系统：策略文档已同步移除相关后续计划，后续不再纳入实现范围
- 已新增专项测试：`tests/test_mystic_signal_engine.py`、`tests/test_rhythm_prompt_service.py`，并扩展映射、上下文、节律测试覆盖周易链路
- 当前完整测试结果：`pytest` 通过 `59` 个测试
- 已接入真实 LLM client：新增 `app/integrations/llm_client.py`，支持基于 OpenAI Responses API 的结构化 JSON 输出
- 已新增 OpenAI 配置项：`OPENAI_API_KEY`、`OPENAI_MODEL`、`OPENAI_TIMEOUT_SECONDS`，并在 `.env.example` 与 `README.md` 中补充使用方式
- `RhythmService` 现已支持“真实 LLM 优先，规则文案回退”的节律生成链路；未配置 provider 或调用失败时仍返回本地规则结果
- `RhythmPromptService` 已补充训练日与休息日双 prompt 生成能力，均明确约束不得使用紫微或星宿系统
- 已新增真实 LLM 相关测试：`tests/test_llm_client.py`、`tests/test_rhythm_service_llm.py`
- 当前完整测试结果：`pytest` 通过 `63` 个测试
- 已新增 DeepSeek provider 支持：`app/integrations/llm_client.py` 新增 `DeepSeekLLMClient`，通过 OpenAI SDK 的兼容接口调用 `https://api.deepseek.com`
- `get_llm_client()` 现支持根据 `LLM_PROVIDER` 在 `openai / deepseek / mock` 之间切换，DeepSeek 配置项已加入 `config.py` 与 `.env.example`
- `RhythmPromptService` 已补充更明确的 JSON 对象提示，以提升 DeepSeek `response_format=json_object` 下的结构化输出稳定性
- `README.md` 已补充 DeepSeek 环境变量示例
- 已补充 LLM 稳态能力：`OpenAILLMClient` 与 `DeepSeekLLMClient` 支持基础重试与调用日志，`RhythmService` 在 LLM 失败回退到规则文案时会标记 `rule_fallback`
- 已新增 `.gitignore`，默认忽略 `.env`、本地数据库、pytest 缓存和上传目录，避免误提交密钥与本地产物
- 测试环境已进一步隔离 LLM：`tests/conftest.py` 会强制 `LLM_PROVIDER=mock`，避免本地 `.env` 干扰自动化测试
- 已修复 `pyproject.toml` 的包发现配置，`python -m pip install -e .` 现可正常安装项目依赖
- 已完成真实 DeepSeek 联调：读取本地 `.env` 后成功返回节律文案，验证 `deepseek-chat` 线上调用链路可用
- 当前完整测试结果：`pytest` 通过 `67` 个测试

## 当前产物

- FastAPI 应用入口：`app/main.py`
- 依赖注入：`app/api/deps.py`
- 路由层：`app/api/v1/`
- 规则引擎：`app/engines/`
- 业务服务：`app/services/`
- mock 多模态集成：`app/integrations/vision_client.py`
- 自动化测试：`tests/test_api.py` + 规则层/服务层/数据库层测试

### 2026-06-06（Phase 2 基础骨架已落地）

- 新增数据库会话管理：`app/db/session.py`
- 新增 SQLAlchemy 模型：`app/models/user.py`、`app/models/workout.py`、`app/models/exercise.py`
- 新增 Alembic 基础文件：`alembic.ini`、`alembic/env.py`、`alembic/script.py.mako`

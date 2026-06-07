# Photo Analysis + Auto Today Plan Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a dedicated photo analysis entry in the sidebar, make "Today Plan" auto-render without a generate button, and enforce one muscle group per day with photo analysis influencing exercise/equipment selection.

**Architecture:** Keep photo analysis as a separate input surface that stores a structured result in the frontend session. `TodayPlanRequest` already supports `photo_analysis`, so the frontend will pass that result into `/api/v1/plans/today` automatically. The plan engine will remain the final authority on single-muscle selection and will normalize any LLM output back into a one-target-group workout.

**Tech Stack:** FastAPI, Pydantic v2, SQLAlchemy, vanilla HTML/CSS/JS, pytest, Browser QA

---

### Task 1: Add photo analysis API and keep the request shape explicit

**Files:**
- Modify: `app/schemas/multimodal.py`
- Modify: `app/api/v1/multimodal.py`
- Modify: `app/services/multimodal_service.py`
- Modify: `app/services/plan_service.py`
- Test: `tests/test_multimodal_api.py`
- Test: `tests/test_plan_service.py`

- [ ] **Step 1: Write the failing test**

```python
def test_photo_analysis_endpoint_returns_equipment_and_environment():
    ...

def test_plan_service_uses_photo_analysis_equipment_override():
    ...
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_multimodal_api.py tests/test_plan_service.py -v`
Expected: fail because `photo_analysis` route/response wiring is incomplete or not yet asserted.

- [ ] **Step 3: Write minimal implementation**

Implement `POST /api/v1/multimodal/photo-analysis` that accepts `user_id` and `image_url`, calls `MultimodalService.photo_to_plan()`, and returns `PhotoAnalysisResult`. Ensure `PlanService._resolve_photo_analysis()` accepts `request.photo_analysis` and `request.image_url` exactly as already modeled in `TodayPlanRequest`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_multimodal_api.py tests/test_plan_service.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add app/schemas/multimodal.py app/api/v1/multimodal.py app/services/multimodal_service.py app/services/plan_service.py tests/test_multimodal_api.py tests/test_plan_service.py
git commit -m "feat: add photo analysis flow for today plan"
```

### Task 2: Enforce single-target-group workouts in the plan engine and prompt

**Files:**
- Modify: `app/engines/plan_engine.py`
- Modify: `app/services/plan_prompt_service.py`
- Modify: `app/schemas/plan.py`
- Test: `tests/test_plan_engine.py`
- Test: `tests/test_plan_service.py`

- [ ] **Step 1: Write the failing test**

```python
def test_plan_engine_returns_one_target_group_only():
    ...

def test_llm_plan_is_normalized_to_one_target_group():
    ...
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_plan_engine.py tests/test_plan_service.py -v`
Expected: fail because the prompt and normalization still permit broader output than the one-group rule.

- [ ] **Step 3: Write minimal implementation**

Update the prompt to explicitly say the daily plan must contain exactly one `target_group`, all items must belong to that one group, and the engine should reject or normalize multi-group output by keeping the first valid target group only. Preserve the current rule fallback behavior.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_plan_engine.py tests/test_plan_service.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add app/engines/plan_engine.py app/services/plan_prompt_service.py app/schemas/plan.py tests/test_plan_engine.py tests/test_plan_service.py
git commit -m "feat: force single muscle group daily plans"
```

### Task 3: Replace the old today-plan form with auto-rendered plan and add a dedicated photo-analysis page

**Files:**
- Modify: `app/static/index.html`
- Modify: `app/static/css/style.css`
- Modify: `app/static/js/app.js`

- [ ] **Step 1: Write the failing test**

Use browser QA expectations rather than unit tests:
- Sidebar contains `首页`, `今日计划`, `训练统计`, `照片分析`
- `今日计划` has no generate button
- `今日计划` renders automatically when opened
- `照片分析` page contains upload and URL input controls
- Dashboard only shows the summary cards you want

- [ ] **Step 2: Run test to verify it fails**

Run the app locally and inspect `http://127.0.0.1:8000/` in the in-app browser.
Expected: current UI still shows the old plan form and old sidebar entries.

- [ ] **Step 3: Write minimal implementation**

Move the photo input into its own sidebar page. Make the plan page auto-call `/api/v1/plans/today` on load using the default user and any stored photo analysis result, then render the response directly. Remove the old generate button and keep the UI themed as a mystic/oracle dashboard.

- [ ] **Step 4: Run test to verify it passes**

Reload the local app in the in-app browser and confirm the new sidebar and auto-rendered plan flow.

- [ ] **Step 5: Commit**

```bash
git add app/static/index.html app/static/css/style.css app/static/js/app.js
git commit -m "feat: auto render today plan and add photo analysis page"
```

### Task 4: End-to-end verification and regression tests

**Files:**
- Modify: `tests/test_api.py`
- Modify: `tests/test_plan_service.py`
- Modify: `tests/test_multimodal_api.py`

- [ ] **Step 1: Write the failing test**

```python
def test_today_plan_auto_uses_photo_analysis_and_single_target_group():
    ...
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest -q`
Expected: fail if the auto-flow or single-group guarantee regresses.

- [ ] **Step 3: Write minimal implementation**

Cover the end-to-end path: photo analysis -> stored frontend payload -> today plan -> one target group -> rendered plan.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add tests/test_api.py tests/test_plan_service.py tests/test_multimodal_api.py
git commit -m "test: cover photo-to-plan auto flow"
```


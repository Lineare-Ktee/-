# 场馆风水场馆版计划 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为 `场馆风水` 增加一条独立的“场馆版计划”链路，返回完整的场馆评估 + 场馆版今日宜 + 训练内容，但不改写原始 `今日计划`。

**Architecture:** 现有 `MultimodalService` 继续负责场馆评估，新增独立的 `VenuePlanService` 负责把场馆评估、原始今日计划基线、天气、恢复和历史摘要组合成一份独立的场馆版计划。API `POST /api/v1/multimodal/venue-fengshui` 直接返回 `{ assessment, plan }`，前端只渲染场馆页，不回写今日计划。

**Tech Stack:** FastAPI, Pydantic, existing plan engines/services, pytest, vanilla JS frontend.

---

### Task 1: 定义场馆版 schema

**Files:**
- Create: `app/schemas/venue.py`
- Modify: `app/schemas/multimodal.py`
- Modify: `app/schemas/__init__.py` if needed
- Test: `tests/test_venue_schema.py`

- [ ] **Step 1: Write the failing test**

```python
from app.schemas.venue import VenueAssessmentResult, VenuePlanOutput, VenueFengshuiResponse

def test_venue_response_contains_assessment_and_plan():
    response = VenueFengshuiResponse(
        assessment=VenueAssessmentResult(
            equipment=["dumbbell"],
            available_equipment=["dumbbell"],
            occupied_equipment=[],
            uncertain_equipment=[],
            fallback_equipment=["bodyweight"],
            equipment_confidence=0.9,
            venue_recommendation="优先哑铃区",
            scene_tag="clear",
            source_mode="note",
        ),
        plan=VenuePlanOutput(
            title="今日宜：臂力强化 · 增肌",
            main_copy="今日金气收束。\n...",
            main_copy_tone="金气收束",
            decision={"should_train": True, "reason": "状态允许训练"},
            rhythm=None,
            workout=None,
            safety_notes=[],
            encouragement="稳稳来",
            venue_recommendation="优先哑铃区",
            venue_status="clear",
            adjustment_level="slight",
            source_tags=["venue", "weather_balanced"],
        ),
    )
    assert response.assessment.scene_tag == "clear"
    assert response.plan.adjustment_level == "slight"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_venue_schema.py -v`
Expected: FAIL because `app/schemas/venue.py` does not exist yet.

- [ ] **Step 3: Write minimal implementation**

Create `VenueAssessmentResult`, `VenuePlanOutput`, `VenueFengshuiResponse`, and `VenuePlanContext` as Pydantic models. Reuse `DecisionOutput`, `RhythmOutput`, and `WorkoutOutput` from `app/schemas/plan.py`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_venue_schema.py -v`
Expected: PASS

### Task 2: Add venue plan service

**Files:**
- Create: `app/services/venue_plan_service.py`
- Modify: `app/api/deps.py`
- Test: `tests/test_venue_plan_service.py`

- [ ] **Step 1: Write the failing test**

```python
async def test_venue_plan_service_returns_independent_venue_plan():
    service = build_service()
    response = await service.generate_venue_plan(...)
    assert response.assessment is not None
    assert response.plan is not None
    assert response.plan.workout is not None
    assert response.plan.adjustment_level in {"same", "slight", "different"}
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_venue_plan_service.py -v`
Expected: FAIL because the service is missing.

- [ ] **Step 3: Write minimal implementation**

Implement `VenuePlanService.generate_venue_plan(...)` to:
- call `MultimodalService.assess_venue_fengshui(...)`
- generate or reuse a base today-plan context
- produce a `VenuePlanOutput`
- return `VenueFengshuiResponse`

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_venue_plan_service.py -v`
Expected: PASS

### Task 3: Expose the combined API response

**Files:**
- Modify: `app/api/v1/multimodal.py`
- Modify: `app/schemas/multimodal.py`
- Test: `tests/test_multimodal_api.py`

- [ ] **Step 1: Write the failing test**

```python
def test_venue_fengshui_endpoint_returns_assessment_and_plan(client):
    response = client.post("/api/v1/multimodal/venue-fengshui", json={...})
    body = response.json()
    assert "assessment" in body
    assert "plan" in body
    assert body["plan"]["title"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_multimodal_api.py::test_venue_fengshui_endpoint_returns_assessment_and_plan -v`
Expected: FAIL because endpoint still returns only the raw assessment schema.

- [ ] **Step 3: Write minimal implementation**

Update the route to call `VenuePlanService` and return the nested response model instead of `PhotoAnalysisResult`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_multimodal_api.py -v`
Expected: PASS

### Task 4: Render the venue plan in the frontend

**Files:**
- Modify: `app/static/index.html`
- Modify: `app/static/js/app.js`
- Modify: `app/static/css/style.css`
- Test: browser smoke check on `http://127.0.0.1:8000/`

- [ ] **Step 1: Write the failing test**

Use the browser to verify `场馆风水` does not yet render `plan.title`, `plan.main_copy`, and `plan.workout` sections.

- [ ] **Step 2: Run test to verify it fails**

Manual expectation: the venue page only shows assessment, not a venue plan.

- [ ] **Step 3: Write minimal implementation**

Add venue plan cards to the `场馆风水` view and render `assessment` + `plan` without touching the `今日计划` view.

- [ ] **Step 4: Run test to verify it passes**

Open `http://127.0.0.1:8000/` and confirm `场馆风水` displays a standalone plan with title, main copy, rhythm, and workout content.

### Task 5: Add regression coverage

**Files:**
- Modify: `tests/test_plan_service.py`
- Modify: `tests/test_photo_to_plan_flow.py`
- Modify: `tests/test_multimodal_api.py`

- [ ] **Step 1: Write the failing test**

Add a regression test that verifies `TodayPlanResponse` stays unchanged when venue fengshui is requested.

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_plan_service.py tests/test_photo_to_plan_flow.py tests/test_multimodal_api.py -v`

- [ ] **Step 3: Write minimal implementation**

Keep venue logic separate from today-plan generation and only share reusable helpers through services.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest -q`
Expected: all tests pass.


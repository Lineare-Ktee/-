# Mystic Copy + Rhythm Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Generate an LLM-assisted mystic main copy for Today Plan and align rhythm output with the same weather, recovery, and target-group imagery.

**Architecture:** Add a focused mystic copy service that consumes the existing plan/recovery/weather/context data and returns structure-friendly prose for the Today Plan page. Keep the plan engine authoritative for workout selection and safety, and let LLM only shape the main copy and rhythm expression. The frontend will render the main copy above the plan decision card and reuse the same output source for rhythm so both pieces feel like one voice.

**Tech Stack:** FastAPI, Pydantic v2, SQLAlchemy, vanilla HTML/CSS/JS, pytest, OpenAI/DeepSeek structured JSON, Browser QA

---

### Task 1: Add mystic copy schema and prompt builder

**Files:**
- Create: `app/schemas/mystic_copy.py`
- Create: `app/services/mystic_copy_prompt_service.py`
- Modify: `app/services/rhythm_prompt_service.py`
- Modify: `app/schemas/plan.py`

- [ ] **Step 1: Write the failing test**

```python
def test_mystic_copy_schema_contains_main_and_rhythm_fields():
    ...

def test_mystic_copy_prompt_mentions_weather_target_group_and_recovery():
    ...
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_mystic_copy_service.py tests/test_rhythm_prompt_service.py -v`
Expected: fail because the mystic copy schema/prompt do not exist yet.

- [ ] **Step 3: Write minimal implementation**

Create a structured output model with `main_copy`, `tone`, `rhythm_copy`, `source_tags`, and `style_version`. Build prompts that force the LLM to use weather, recovery, and target-group imagery, keep the daily plan focused on a single muscle group, and preserve the current safety/plan conclusions.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_mystic_copy_service.py tests/test_rhythm_prompt_service.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add app/schemas/mystic_copy.py app/services/mystic_copy_prompt_service.py app/services/rhythm_prompt_service.py app/schemas/plan.py tests/test_mystic_copy_service.py tests/test_rhythm_prompt_service.py
git commit -m "feat: add mystic copy prompt and schema"
```

### Task 2: Generate mystic main copy in PlanService

**Files:**
- Create: `app/services/mystic_copy_service.py`
- Modify: `app/services/plan_service.py`
- Modify: `app/api/deps.py`
- Modify: `app/schemas/plan.py`
- Modify: `app/services/rhythm_service.py`

- [ ] **Step 1: Write the failing test**

```python
def test_today_plan_includes_mystic_main_copy():
    ...

def test_rhythm_and_main_copy_share_the_same_target_group_voice():
    ...
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_plan_service.py tests/test_api.py -v`
Expected: fail because TodayPlanResponse does not yet expose the main copy.

- [ ] **Step 3: Write minimal implementation**

Wire the mystic copy service into `PlanService`, feed it the resolved context, and include the returned `main_copy` in `TodayPlanResponse`. Keep workout generation and rhythm generation unchanged except for the new shared imagery source.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_plan_service.py tests/test_api.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add app/services/mystic_copy_service.py app/services/plan_service.py app/api/deps.py app/schemas/plan.py app/services/rhythm_service.py tests/test_plan_service.py tests/test_api.py
git commit -m "feat: add mystic main copy to today plan"
```

### Task 3: Render the new copy in the frontend Today Plan page

**Files:**
- Modify: `app/static/index.html`
- Modify: `app/static/js/app.js`
- Modify: `app/static/css/style.css`

- [ ] **Step 1: Write the failing test**

Use browser QA expectations:
- Today Plan shows the new main copy above the decision card
- Rhythm copy uses the same weather/body-part imagery tone
- The page still auto-renders with no generate button

- [ ] **Step 2: Run test to verify it fails**

Open `http://127.0.0.1:8000/` in the in-app browser and inspect the Today Plan view.
Expected: current layout still lacks the new main copy region.

- [ ] **Step 3: Write minimal implementation**

Add a dedicated main-copy block in the Today Plan view, populate it from the API response, and keep the overall mystic/oracle styling consistent with the existing sidebar.

- [ ] **Step 4: Run test to verify it passes**

Reload the local app in the in-app browser and confirm the new copy area renders.

- [ ] **Step 5: Commit**

```bash
git add app/static/index.html app/static/js/app.js app/static/css/style.css
git commit -m "feat: show mystic main copy in today plan"
```

### Task 4: End-to-end regression and browser verification

**Files:**
- Modify: `tests/test_api.py`
- Modify: `tests/test_plan_service.py`
- Modify: `tests/test_rhythm_service.py`

- [ ] **Step 1: Write the failing test**

```python
def test_today_plan_main_copy_mentions_weather_and_target_group():
    ...
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest -q`
Expected: fail until the full main-copy pipeline is wired.

- [ ] **Step 3: Write minimal implementation**

Cover the full path from weather and recovery context through main copy generation to browser rendering.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add tests/test_api.py tests/test_plan_service.py tests/test_rhythm_service.py
git commit -m "test: cover mystic copy today plan flow"
```

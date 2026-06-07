from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.multimodal import PhotoAnalysisResult
from app.schemas.plan import DecisionOutput, RhythmOutput, WorkoutOutput


class VenueAssessmentResult(PhotoAnalysisResult):
    """场馆风水评估结果。

    兼容 PhotoAnalysisResult 的字段，额外补充场馆状态，便于独立返回给前端。
    """

    scene_tag: Literal["clear", "crowded", "uncertain", "blocked"] = "uncertain"
    source_mode: Literal["image", "note", "image+note"] = "note"


class VenuePlanContext(BaseModel):
    user_id: str
    base_today_plan: dict | None = None
    assessment: VenueAssessmentResult
    weather: dict | None = None
    recovery: dict | None = None
    history_summary: dict | None = None
    manual_state: dict | None = None
    target_group: str | None = None
    candidate_groups: list[str] = Field(default_factory=list)
    blocked_groups: list[str] = Field(default_factory=list)
    adjustment_level: Literal["same", "slight", "different"] = "same"
    venue_mode: bool = True


class VenuePlanOutput(BaseModel):
    title: str
    main_copy: str | None = None
    main_copy_tone: str | None = None
    decision: DecisionOutput
    rhythm: RhythmOutput | None = None
    workout: WorkoutOutput | None = None
    safety_notes: list[str]
    encouragement: str
    venue_recommendation: str | None = None
    venue_status: Literal["clear", "crowded", "blocked", "uncertain"] = "uncertain"
    adjustment_level: Literal["same", "slight", "different"] = "same"
    source_tags: list[str] = Field(default_factory=list)
    environment_source: str | None = None


class VenueFengshuiResponse(BaseModel):
    assessment: VenueAssessmentResult
    plan: VenuePlanOutput

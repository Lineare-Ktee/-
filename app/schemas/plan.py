from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.multimodal import PhotoAnalysisResult


class LocationInput(BaseModel):
    city: str | None = None
    lat: float | None = None
    lon: float | None = None


class ManualStateInput(BaseModel):
    sleep_quality: Literal["poor", "normal", "good"] = "normal"
    soreness_level: int = Field(default=0, ge=0, le=10)
    available_minutes: int = Field(default=45, ge=10, le=180)


class TodayPlanRequest(BaseModel):
    user_id: UUID
    location: LocationInput | None = None
    manual_state: ManualStateInput = Field(default_factory=ManualStateInput)
    equipment_override: list[str] | None = None
    rhythm_mode: bool = True
    image_url: str | None = Field(default=None, description="训练环境照片 URL，后端自动分析后影响计划生成")
    photo_analysis: PhotoAnalysisResult | None = Field(
        default=None,
        description="照片分析结果（客户端先调 detect 再传结果，或由后端根据 image_url 自动填充）",
    )


class WorkoutItem(BaseModel):
    exercise_name: str
    sets: int
    reps: str
    rest_seconds: int
    animation_url: str | None = None
    tips: list[str] = Field(default_factory=list)


class RhythmOutput(BaseModel):
    theme: str
    yi: list[str]
    ji: list[str]
    explanation: str
    risk_level: Literal["low", "medium", "high"]
    source_tags: list[str] = Field(default_factory=list)
    style_version: str = "v1"


class DecisionOutput(BaseModel):
    should_train: bool
    reason: str


class WorkoutOutput(BaseModel):
    title: str
    target_group: str | None = None
    duration_min: int
    intensity: Literal["low", "medium", "high"]
    items: list[WorkoutItem]


class RhythmContext(BaseModel):
    should_train: bool
    decision_reason: str | None = None
    recovery_level: Literal["poor", "normal", "good"]
    recovery_score: int
    weather_tag: str = "balanced"
    extreme_weather: bool = False
    temperature: int | float | None = None
    air_quality_level: str = "good"
    heat_risk: str = "low"
    humidity_level: str = "normal"
    rain_risk: str = "low"
    target_group: str | None = None
    workout_intensity: Literal["low", "medium", "high"] | None = None
    workout_duration: int | None = None
    recent_muscle_group_counts: dict[str, int] = Field(default_factory=dict)
    recent_total_completed_records: int = 0
    continuous_training_days: int = 0
    recent_high_effort_count: int = 0
    dominant_muscle_groups: list[str] = Field(default_factory=list)
    history_bias: str = "balanced"
    five_element: str | None = None
    five_element_label: str | None = None
    solar_term: str | None = None
    solar_term_slug: str | None = None
    solar_term_guidance: str | None = None
    zhouyi_hexagram_name: str | None = None
    zhouyi_hexagram_slug: str | None = None
    zhouyi_hexagram_symbol: str | None = None
    zhouyi_guidance: str | None = None
    environment_source: str | None = None
    photo_summary: str | None = None
    photo_equipment: list[str] = Field(default_factory=list)


class MysticSignalProfile(BaseModel):
    theme: str
    risk_level: Literal["low", "medium", "high"]
    fusion_tags: list[str] = Field(default_factory=list)
    narrative_focus: str
    zhouyi_hexagram_name: str
    zhouyi_hexagram_slug: str
    zhouyi_hexagram_symbol: str
    zhouyi_guidance: str
    prompt_clues: list[str] = Field(default_factory=list)


class TodayPlanResponse(BaseModel):
    plan_id: UUID | None = None
    title: str
    main_copy: str | None = None
    main_copy_tone: str | None = None
    decision: DecisionOutput
    rhythm: RhythmOutput | None = None
    workout: WorkoutOutput | None = None
    safety_notes: list[str]
    encouragement: str
    environment_source: str | None = Field(
        default=None,
        description="如果计划基于照片分析生成，此处描述该来源",
    )

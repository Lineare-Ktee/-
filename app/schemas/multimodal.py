from uuid import UUID

from pydantic import BaseModel, Field, HttpUrl


class PhotoAnalysisResult(BaseModel):
    """照片分析结果结构 — 连接视觉分析到计划生成的核心 schema。"""

    equipment: list[str] = Field(default_factory=list, description="识别出的器械列表（标准名）")
    confidence: float = Field(default=0.0, ge=0, le=1, description="识别置信度")
    environment_summary: str | None = Field(default=None, description="环境描述（自然语言）")
    equipment_override: list[str] | None = Field(default=None, description="用于 PlanEngine 的器械覆盖列表")
    available_equipment: list[str] = Field(default_factory=list, description="可用器械")
    occupied_equipment: list[str] = Field(default_factory=list, description="被占用器械")
    uncertain_equipment: list[str] = Field(default_factory=list, description="状态不确定的器械")
    equipment_confidence: float = Field(default=0.0, ge=0, le=1, description="器械可用性判断置信度")
    venue_note: str | None = Field(default=None, description="场馆风水判断附注")
    fallback_equipment: list[str] = Field(default_factory=list, description="可替代器械")
    venue_recommendation: str | None = Field(default=None, description="场馆风水建议")


class PhotoAnalysisRequest(BaseModel):
    user_id: UUID
    image_url: str = Field(
        ...,
        description="图片 URL 或 data URL。前端可直接上传文件后转成 data URL 再传给后端。",
    )


class VenueFengshuiRequest(BaseModel):
    user_id: UUID
    image_url: str | None = Field(default=None, description="可选图片 URL 或 data URL")
    user_note: str | None = Field(default=None, description="可选文字补充，例如：卧推架有人")


class EquipmentDetectRequest(BaseModel):
    user_id: UUID
    image_url: HttpUrl


class EquipmentDetectResponse(BaseModel):
    equipment: list[str]
    confidence: float = Field(ge=0, le=1)
    suggestion: str


class BodyGoalRequest(BaseModel):
    user_id: UUID
    image_url: HttpUrl
    goal: str


class BodyGoalResponse(BaseModel):
    asset_id: UUID
    output_url: HttpUrl
    disclaimer: str


class FormCheckRequest(BaseModel):
    user_id: UUID
    exercise_name: str
    video_url: HttpUrl


class FormCheckResponse(BaseModel):
    issues: list[str]
    suggestions: list[str]
    disclaimer: str

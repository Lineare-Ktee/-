from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


GOAL_VALUES = Literal[
    "gain_muscle",
    "lose_fat",
    "general_fitness",
    "strength",
    "endurance",
]

EXPERIENCE_LEVEL_VALUES = Literal[
    "beginner",
    "intermediate",
    "advanced",
]


class UserProfileRequest(BaseModel):
    """创建/更新用户画像请求。"""

    user_id: UUID = Field(..., description="用户 ID（由客户端生成）")
    nickname: str = Field(..., min_length=1, max_length=64, description="昵称")
    gender: str | None = Field(default=None, max_length=16, description="性别")
    age: int | None = Field(default=None, ge=12, le=120, description="年龄")
    height_cm: float | None = Field(default=None, ge=100, le=250, description="身高（厘米）")
    weight_kg: float | None = Field(default=None, ge=20, le=300, description="体重（公斤）")
    goal: GOAL_VALUES = Field(default="general_fitness", description="健身目标")
    experience_level: EXPERIENCE_LEVEL_VALUES = Field(default="beginner", description="经验等级")


class UserProfileResponse(BaseModel):
    """用户画像响应。"""

    user_id: UUID
    nickname: str
    gender: str | None = None
    age: int | None = None
    height_cm: float | None = None
    weight_kg: float | None = None
    goal: str
    experience_level: str
    created_at: datetime | None = None
    updated_at: datetime | None = None

from pydantic import BaseModel, Field


class ExerciseOutput(BaseModel):
    name: str
    muscle_group: str
    equipment: str
    difficulty: str
    animation_url: str | None = None
    tips: list[str] = Field(default_factory=list)
    common_mistakes: list[str] = Field(default_factory=list)
    safety_notes: list[str] = Field(default_factory=list)


class ExerciseListResponse(BaseModel):
    items: list[ExerciseOutput]


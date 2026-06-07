from pydantic import BaseModel, Field


class MysticCopyOutput(BaseModel):
    """玄学主文案的结构化输出。"""

    main_copy: str
    tone: str
    source_tags: list[str] = Field(default_factory=list)
    style_version: str = "llm_v1"

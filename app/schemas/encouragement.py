from pydantic import BaseModel


class EncouragementOutput(BaseModel):
    """LLM 生成的鼓励文案结构化输出。"""
    message: str

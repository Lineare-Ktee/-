from __future__ import annotations

from typing import Any


class GymAIError(Exception):
    """业务异常基类。"""

    def __init__(self, message: str, code: str = "internal_error", status_code: int = 500, details: Any = None):
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details
        super().__init__(self.message)

    def to_dict(self) -> dict:
        d: dict[str, Any] = {
            "error": {"code": self.code, "message": self.message},
        }
        if self.details:
            d["error"]["details"] = self.details
        return d


class NotFoundError(GymAIError):
    def __init__(self, message: str = "资源不存在", details: Any = None):
        super().__init__(message=message, code="not_found", status_code=404, details=details)


class ValidationError(GymAIError):
    def __init__(self, message: str = "请求参数校验失败", details: Any = None):
        super().__init__(message=message, code="validation_error", status_code=422, details=details)


class ExternalServiceError(GymAIError):
    def __init__(self, message: str = "外部服务调用失败", details: Any = None):
        super().__init__(message=message, code="external_service_error", status_code=502, details=details)


class RateLimitError(GymAIError):
    def __init__(self, message: str = "请求过于频繁，请稍后再试", details: Any = None):
        super().__init__(message=message, code="rate_limit", status_code=429, details=details)


class LLMError(GymAIError):
    def __init__(self, message: str = "AI 服务暂时不可用，已使用规则回退", details: Any = None):
        super().__init__(message=message, code="llm_error", status_code=503, details=details)

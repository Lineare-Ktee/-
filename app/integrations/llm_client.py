from __future__ import annotations

import json
import logging
import time
from typing import Any


class _BaseLLMClient:
    logger = logging.getLogger("gymai.llm")

    @staticmethod
    def _schema_name(output_model: type) -> str:
        return output_model.__name__.replace("Output", "").lower() or "response"

    @staticmethod
    def _extract_responses_payload(response: Any) -> dict[str, Any]:
        if isinstance(response, dict):
            if response.get("output_parsed") is not None:
                return response["output_parsed"]
            if response.get("output_text"):
                return json.loads(response["output_text"])
            raise ValueError("LLM 返回中缺少结构化输出内容。")

        output_parsed = getattr(response, "output_parsed", None)
        if output_parsed is not None:
            if hasattr(output_parsed, "model_dump"):
                return output_parsed.model_dump()
            return output_parsed

        output_text = getattr(response, "output_text", None)
        if output_text:
            return json.loads(output_text)

        raise ValueError("LLM 返回中缺少结构化输出内容。")

    @staticmethod
    def _extract_chat_completion_payload(response: Any) -> dict[str, Any]:
        if isinstance(response, dict):
            choices = response.get("choices") or []
            if not choices:
                raise ValueError("LLM 返回中缺少 choices。")
            message = choices[0].get("message") or {}
            content = message.get("content")
            if not content:
                raise ValueError("LLM 返回中缺少 JSON content。")
            return json.loads(content)

        choices = getattr(response, "choices", None)
        if not choices:
            raise ValueError("LLM 返回中缺少 choices。")
        message = getattr(choices[0], "message", None)
        content = getattr(message, "content", None)
        if not content:
            raise ValueError("LLM 返回中缺少 JSON content。")
        return json.loads(content)


class OpenAILLMClient(_BaseLLMClient):
    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        timeout_seconds: float = 20.0,
        max_retries: int = 0,
        sdk_client: Any | None = None,
    ):
        self.api_key = api_key
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.client = sdk_client or self._build_client()

    def _build_client(self) -> Any:
        from openai import OpenAI

        return OpenAI(api_key=self.api_key, timeout=self.timeout_seconds)

    def generate_structured_json(self, *, system_prompt: str, user_prompt: str, output_model: type):
        last_error = None
        for attempt in range(self.max_retries + 1):
            started_at = time.perf_counter()
            try:
                response = self.client.responses.create(
                    model=self.model,
                    input=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    text={
                        "format": {
                            "type": "json_schema",
                            "name": self._schema_name(output_model),
                            "schema": output_model.model_json_schema(),
                            "strict": True,
                        }
                    },
                )
                elapsed_ms = int((time.perf_counter() - started_at) * 1000)
                self.logger.info(
                    "openai llm request success model=%s attempt=%s elapsed_ms=%s",
                    self.model,
                    attempt + 1,
                    elapsed_ms,
                )
                return output_model.model_validate(self._extract_responses_payload(response))
            except Exception as exc:
                elapsed_ms = int((time.perf_counter() - started_at) * 1000)
                self.logger.warning(
                    "openai llm request failed model=%s attempt=%s elapsed_ms=%s error=%s",
                    self.model,
                    attempt + 1,
                    elapsed_ms,
                    type(exc).__name__,
                )
                last_error = exc

        assert last_error is not None
        raise last_error


class DeepSeekLLMClient(_BaseLLMClient):
    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        base_url: str = "https://api.deepseek.com",
        timeout_seconds: float = 20.0,
        max_retries: int = 0,
        sdk_client: Any | None = None,
    ):
        self.api_key = api_key
        self.model = model
        self.base_url = base_url
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.client = sdk_client or self._build_client()

    def _build_client(self) -> Any:
        from openai import OpenAI

        return OpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            timeout=self.timeout_seconds,
        )

    def generate_structured_json(self, *, system_prompt: str, user_prompt: str, output_model: type):
        last_error = None
        for attempt in range(self.max_retries + 1):
            started_at = time.perf_counter()
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    response_format={"type": "json_object"},
                )
                elapsed_ms = int((time.perf_counter() - started_at) * 1000)
                self.logger.info(
                    "deepseek llm request success model=%s attempt=%s elapsed_ms=%s",
                    self.model,
                    attempt + 1,
                    elapsed_ms,
                )
                return output_model.model_validate(self._extract_chat_completion_payload(response))
            except Exception as exc:
                elapsed_ms = int((time.perf_counter() - started_at) * 1000)
                self.logger.warning(
                    "deepseek llm request failed model=%s attempt=%s elapsed_ms=%s error=%s",
                    self.model,
                    attempt + 1,
                    elapsed_ms,
                    type(exc).__name__,
                )
                last_error = exc

        assert last_error is not None
        raise last_error

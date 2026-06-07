import pytest

from app.integrations.llm_client import DeepSeekLLMClient, OpenAILLMClient
from app.schemas.plan import RhythmOutput


class StubResponsesAPI:
    def __init__(self, payload):
        self.payload = payload
        self.last_kwargs = None
        self.call_count = 0

    def create(self, **kwargs):
        self.call_count += 1
        self.last_kwargs = kwargs
        if isinstance(self.payload, list):
            item = self.payload[min(self.call_count - 1, len(self.payload) - 1)]
            if isinstance(item, Exception):
                raise item
            return item
        return self.payload


class StubOpenAIClient:
    def __init__(self, payload: dict):
        self.responses = StubResponsesAPI(payload)


class StubChatCompletionsAPI:
    def __init__(self, payload):
        self.payload = payload
        self.last_kwargs = None
        self.call_count = 0

    def create(self, **kwargs):
        self.call_count += 1
        self.last_kwargs = kwargs
        if isinstance(self.payload, list):
            item = self.payload[min(self.call_count - 1, len(self.payload) - 1)]
            if isinstance(item, Exception):
                raise item
            return item
        return self.payload


class StubDeepSeekClient:
    def __init__(self, payload: dict):
        self.chat = type("ChatNamespace", (), {"completions": StubChatCompletionsAPI(payload)})()


def test_openai_llm_client_builds_structured_output_request() -> None:
    sdk_client = StubOpenAIClient(
        {
            "output_parsed": {
                "theme": "稳中轮换",
                "yi": ["腿部训练", "守住质量"],
                "ji": ["重复堆同一肌群"],
                "explanation": "基于复卦、木行与芒种节律，今天宜轮换推进。",
                "risk_level": "medium",
                "source_tags": ["history_rotation", "zhouyi_fu"],
                "style_version": "llm_v1",
            }
        }
    )
    client = OpenAILLMClient(api_key="test-key", model="gpt-5-mini", sdk_client=sdk_client)

    result = client.generate_structured_json(
        system_prompt="system",
        user_prompt="user",
        output_model=RhythmOutput,
    )

    assert isinstance(result, RhythmOutput)
    assert result.theme == "稳中轮换"
    assert sdk_client.responses.last_kwargs is not None
    assert sdk_client.responses.last_kwargs["model"] == "gpt-5-mini"
    assert sdk_client.responses.last_kwargs["input"][0]["role"] == "system"
    assert sdk_client.responses.last_kwargs["input"][1]["role"] == "user"
    assert sdk_client.responses.last_kwargs["text"]["format"]["type"] == "json_schema"


def test_openai_llm_client_raises_when_response_missing_payload() -> None:
    sdk_client = StubOpenAIClient({"id": "resp_123"})
    client = OpenAILLMClient(api_key="test-key", model="gpt-5-mini", sdk_client=sdk_client)

    with pytest.raises(ValueError):
        client.generate_structured_json(
            system_prompt="system",
            user_prompt="user",
            output_model=RhythmOutput,
        )


def test_deepseek_llm_client_builds_json_object_request() -> None:
    sdk_client = StubDeepSeekClient(
        {
            "choices": [
                {
                    "message": {
                        "content": (
                            '{"theme":"稳中轮换","yi":["腿部训练"],"ji":["重复堆同一肌群"],'
                            '"explanation":"基于复卦、木行与芒种节律，今天宜轮换推进。",'
                            '"risk_level":"medium","source_tags":["history_rotation","zhouyi_fu"],'
                            '"style_version":"llm_v1"}'
                        )
                    }
                }
            ]
        }
    )
    client = DeepSeekLLMClient(
        api_key="test-key",
        model="deepseek-v4-flash",
        base_url="https://api.deepseek.com",
        sdk_client=sdk_client,
    )

    result = client.generate_structured_json(
        system_prompt="system json",
        user_prompt="user json",
        output_model=RhythmOutput,
    )

    assert isinstance(result, RhythmOutput)
    assert result.theme == "稳中轮换"
    assert sdk_client.chat.completions.last_kwargs is not None
    assert sdk_client.chat.completions.last_kwargs["model"] == "deepseek-v4-flash"
    assert sdk_client.chat.completions.last_kwargs["messages"][0]["role"] == "system"
    assert sdk_client.chat.completions.last_kwargs["response_format"]["type"] == "json_object"


def test_deepseek_llm_client_raises_when_response_missing_content() -> None:
    sdk_client = StubDeepSeekClient({"choices": [{"message": {"content": ""}}]})
    client = DeepSeekLLMClient(
        api_key="test-key",
        model="deepseek-v4-flash",
        sdk_client=sdk_client,
    )

    with pytest.raises(ValueError):
        client.generate_structured_json(
            system_prompt="system json",
            user_prompt="user json",
            output_model=RhythmOutput,
        )


def test_deepseek_llm_client_retries_once_before_success() -> None:
    sdk_client = StubDeepSeekClient(
        [
            RuntimeError("temporary"),
            {
                "choices": [
                    {
                        "message": {
                            "content": (
                                '{"theme":"稳中控制","yi":["控制节奏"],"ji":["连续加码"],'
                                '"explanation":"重试后成功。","risk_level":"medium",'
                                '"source_tags":["retry_success"],"style_version":"llm_v1"}'
                            )
                        }
                    }
                ]
            },
        ]
    )
    client = DeepSeekLLMClient(
        api_key="test-key",
        model="deepseek-chat",
        sdk_client=sdk_client,
        max_retries=1,
    )

    result = client.generate_structured_json(
        system_prompt="system json",
        user_prompt="user json",
        output_model=RhythmOutput,
    )

    assert result.explanation == "重试后成功。"
    assert sdk_client.chat.completions.call_count == 2

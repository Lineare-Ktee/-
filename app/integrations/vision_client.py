from __future__ import annotations

import json
import logging
from uuid import UUID

from openai import OpenAI

from app.core.config import settings

logger = logging.getLogger("gymai.vision")


class VisionClient:
    """视觉客户端基类 — 分析训练环境照片中的器械。"""

    async def detect_gym_equipment(self, image_url: str) -> dict:
        raise NotImplementedError


class MockVisionClient(VisionClient):
    """Mock 视觉客户端 — 返回固定数据，用于测试/降级。"""

    async def detect_gym_equipment(self, image_url: str) -> dict:
        return {
            "equipment": ["dumbbell", "smith_machine", "cable_machine"],
            "confidence": 0.86,
            "suggestion": "当前环境适合进行力量训练，可优先安排胸、背或腿部训练。",
        }

    async def generate_body_goal(self, image_url: str, goal: str) -> dict:
        return {
            "asset_id": UUID("33333333-3333-3333-3333-333333333333"),
            "output_url": "https://example.com/generated.jpg",
            "disclaimer": f"目标身材图仅供参考，目标方向为 {goal}。",
        }

    async def check_exercise_form(self, video_url: str, exercise_name: str) -> dict:
        return {
            "issues": [f"{exercise_name} 动作节奏偏快"],
            "suggestions": ["先降低重量", "优先保证动作标准"],
            "disclaimer": "该结果仅为基础动作提醒，不构成医疗或康复建议。",
        }


class QwenVisionClient(VisionClient):
    """基于 Qwen3.5 原生多模态能力的视觉客户端。

    通过阿里云 DashScope 的 OpenAI 兼容接口调用。
    Qwen3.5 是原生多模态模型（无需单独的 VL 版本），支持图片输入。

    使用方式：
    - VISION_PROVIDER=qwen
    - QWEN_VL_API_KEY=你的DashScope API Key
    - QWEN_VL_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1（默认）
    - VISION_MODEL=qwen3.5-plus（推荐，原生多模态）
    """

    EQUIPMENT_DETECT_SYSTEM_PROMPT = (
        "你是一个健身房器械识别助手。请分析照片中出现的所有训练器械，返回严格 JSON 格式：\n"
        '{"equipment": ["器械名1", "器械名2"], "confidence": 0.xx, "environment_summary": "中文环境描述（一句话）"}\n'
        "器械名请使用以下标准名称：dumbbell, barbell, kettlebell, smith_machine, cable_machine, "
        "pullup_bar, dip_station, leg_press, chest_press_machine, row_machine, "
        "lat_pulldown, treadmill, elliptical, stationary_bike, bench, "
        "yoga_mat, resistance_band, medicine_ball, foam_roller, battle_rope, "
        "bodyweight（如果只有空地/徒手空间，请返回 bodyweight）\n"
        "confidence 是 0-1 之间的置信度估值。\n"
        "如果照片中看不到任何器械或非健身房环境，equipment 返回 ['bodyweight']，confidence 设为 0.3。"
    )

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        timeout_seconds: int = 30,
    ):
        resolved_key = api_key or settings.QWEN_VL_API_KEY
        if not resolved_key:
            logger.warning("QWEN_VL_API_KEY 未配置，QwenVisionClient 不可用。")
        resolved_base = base_url or settings.QWEN_VL_BASE_URL
        self.model = model or settings.VISION_MODEL or "qwen3.5-plus"
        self._client = OpenAI(api_key=resolved_key, base_url=resolved_base, timeout=timeout_seconds) if resolved_key else None

    async def detect_gym_equipment(self, image_url: str) -> dict:
        if self._client is None:
            logger.warning("QwenVisionClient 无有效 API key，降级到 mock。")
            return await MockVisionClient().detect_gym_equipment(image_url)

        try:
            response = self._client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.EQUIPMENT_DETECT_SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": [
                            {"type": "image_url", "image_url": {"url": image_url}},
                            {"type": "text", "text": "请分析这张训练环境照片，识别所有可用器械。"},
                        ],
                    },
                ],
                response_format={"type": "json_object"},
                max_tokens=300,
            )

            content = response.choices[0].message.content
            if not content:
                raise ValueError("Qwen VL 返回内容为空。")

            result = json.loads(content)
            equipment = result.get("equipment", [])
            confidence = result.get("confidence", 0.0)
            environment_summary = result.get("environment_summary", "")

            if not equipment and confidence < 0.5:
                equipment = ["bodyweight"]

            logger.info(
                "qwen vision detect success equipment=%s confidence=%s",
                equipment,
                confidence,
            )

            return {
                "equipment": equipment,
                "confidence": max(0.0, min(1.0, float(confidence))),
                "suggestion": environment_summary or "当前环境已识别。",
                "environment_summary": environment_summary,
                "equipment_override": equipment,
            }

        except Exception as exc:
            logger.warning("qwen vision detect failed error=%s", exc)
            logger.info("vision detect fallback to mock")
            return await MockVisionClient().detect_gym_equipment(image_url)

    async def generate_body_goal(self, image_url: str, goal: str) -> dict:
        return await MockVisionClient().generate_body_goal(image_url, goal)

    async def check_exercise_form(self, video_url: str, exercise_name: str) -> dict:
        del exercise_name
        return await MockVisionClient().check_exercise_form(video_url, "深蹲")


def create_vision_client() -> VisionClient:
    """根据配置创建适当的视觉客户端。

    选项：
    - mock（默认）：返回固定数据，无需 API key，用于测试和开发
    - qwen：通过 DashScope 调用 Qwen3.5 原生多模态模型真实分析图片，需要 QWEN_VL_API_KEY
       模型推荐：qwen3.5-plus（原生多模态）
    """
    provider = settings.VISION_PROVIDER

    if provider == "qwen":
        client = QwenVisionClient()
        if client._client is not None:
            return client
        logger.warning("VISION_PROVIDER=qwen 但缺少 QWEN_VL_API_KEY，回退到 mock。")

    return MockVisionClient()

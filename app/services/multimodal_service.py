from __future__ import annotations

from app.schemas.multimodal import PhotoAnalysisResult
from app.schemas.venue import VenueAssessmentResult


class MultimodalService:
    def __init__(self, vision_client):
        self.vision_client = vision_client

    async def detect_equipment(self, image_url: str) -> dict:
        return await self.vision_client.detect_gym_equipment(image_url)

    async def generate_body_goal(self, image_url: str, goal: str) -> dict:
        return await self.vision_client.generate_body_goal(image_url, goal)

    async def check_form(self, video_url: str, exercise_name: str) -> dict:
        return await self.vision_client.check_exercise_form(video_url, exercise_name)

    async def photo_to_plan(self, image_url: str) -> PhotoAnalysisResult:
        """分析图片，返回 PlanService 可以直接消费的结构化结果。"""
        raw = await self.vision_client.detect_gym_equipment(image_url)

        equipment = raw.get("equipment", [])
        confidence = float(raw.get("confidence", 0.0))
        environment_summary = raw.get("environment_summary") or raw.get("suggestion", "")
        equipment_override = raw.get("equipment_override", equipment)

        return PhotoAnalysisResult(
            equipment=equipment,
            confidence=confidence,
            environment_summary=environment_summary,
            equipment_override=equipment_override or equipment,
        )

    @staticmethod
    def _normalize_tokens(text: str | None) -> str:
        return (text or "").strip().lower()

    @staticmethod
    def _infer_occupied_equipment(note: str | None, equipment: list[str]) -> list[str]:
        normalized = MultimodalService._normalize_tokens(note)
        occupied: list[str] = []
        if not normalized:
            return occupied

        mapping = {
            "哑铃": "dumbbell",
            "卧推": "bench_press",
            "深蹲": "squat_rack",
            "史密斯": "smith_machine",
            "龙门架": "cable_machine",
            "拉力器": "cable_machine",
            "杠铃": "barbell",
            "壶铃": "kettlebell",
        }

        for keyword, equipment_name in mapping.items():
            if keyword in normalized and equipment_name not in occupied:
                occupied.append(equipment_name)

        if "有人" in normalized or "占用" in normalized or "在用" in normalized:
            for item in equipment:
                if item not in occupied:
                    occupied.append(item)
        return occupied

    @staticmethod
    def _build_venue_recommendation(
        *,
        available_equipment: list[str],
        occupied_equipment: list[str],
        uncertain_equipment: list[str],
    ) -> str:
        if occupied_equipment and available_equipment:
            return f"优先使用空闲器械：{', '.join(available_equipment)}；被占用器械：{', '.join(occupied_equipment)}。"
        if occupied_equipment:
            return f"今天器械较紧，优先改为徒手或低门槛器械，避开：{', '.join(occupied_equipment)}。"
        if uncertain_equipment:
            return f"器械状态有些不确定，建议先按空闲器械安排，再现场微调：{', '.join(uncertain_equipment)}。"
        return "场馆气场平稳，可以按原计划推进。"

    async def assess_venue_fengshui(
        self,
        image_url: str | None = None,
        user_note: str | None = None,
    ) -> VenueAssessmentResult:
        """评估场馆器械空位和现场气场，作为独立入口使用。"""
        raw: dict = {}
        if image_url:
            raw = await self.vision_client.detect_gym_equipment(image_url)

        equipment = list(raw.get("equipment", []))
        confidence = float(raw.get("confidence", 0.0))
        environment_summary = raw.get("environment_summary") or raw.get("suggestion", "")
        equipment_override = raw.get("equipment_override", equipment)

        occupied_equipment = self._infer_occupied_equipment(user_note, equipment)
        available_equipment = [item for item in equipment if item not in occupied_equipment]
        uncertain_equipment: list[str] = []
        if not image_url:
            uncertain_equipment = equipment[:]
        elif user_note and not occupied_equipment:
            uncertain_equipment = equipment[:1]

        if occupied_equipment and not available_equipment:
            available_equipment = ["bodyweight"]

        equipment_confidence = confidence if image_url else 0.55
        if user_note and occupied_equipment:
            equipment_confidence = min(1.0, equipment_confidence + 0.1)

        fallback_equipment = available_equipment[:]
        venue_note = user_note or environment_summary or "场馆风水已评估。"

        if occupied_equipment and not available_equipment:
            scene_tag = "blocked"
        elif occupied_equipment and available_equipment:
            scene_tag = "crowded"
        elif uncertain_equipment:
            scene_tag = "uncertain"
        else:
            scene_tag = "clear"

        if image_url and user_note:
            source_mode = "image+note"
        elif image_url:
            source_mode = "image"
        else:
            source_mode = "note"

        venue_recommendation = self._build_venue_recommendation(
            available_equipment=available_equipment,
            occupied_equipment=occupied_equipment,
            uncertain_equipment=uncertain_equipment,
        )

        return VenueAssessmentResult(
            equipment=equipment,
            confidence=confidence,
            environment_summary=environment_summary or venue_note,
            equipment_override=equipment_override or equipment,
            available_equipment=available_equipment,
            occupied_equipment=occupied_equipment,
            uncertain_equipment=uncertain_equipment,
            equipment_confidence=equipment_confidence,
            venue_note=venue_note,
            fallback_equipment=fallback_equipment,
            venue_recommendation=venue_recommendation,
            scene_tag=scene_tag,
            source_mode=source_mode,
        )

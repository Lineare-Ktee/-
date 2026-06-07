from fastapi import APIRouter, Depends

from app.api.deps import get_multimodal_service
from app.schemas.multimodal import (
    BodyGoalRequest,
    BodyGoalResponse,
    PhotoAnalysisRequest,
    PhotoAnalysisResult,
    EquipmentDetectRequest,
    EquipmentDetectResponse,
    FormCheckRequest,
    FormCheckResponse,
    VenueFengshuiRequest,
)
from app.schemas.venue import VenueFengshuiResponse
from app.services.multimodal_service import MultimodalService
from app.api.deps import get_venue_plan_service
from app.services.venue_plan_service import VenuePlanService


router = APIRouter()


@router.post("/photo-analysis", response_model=PhotoAnalysisResult)
async def analyze_photo(
    request: PhotoAnalysisRequest,
    service: MultimodalService = Depends(get_multimodal_service),
) -> PhotoAnalysisResult:
    return await service.photo_to_plan(request.image_url)


@router.post("/venue-fengshui", response_model=VenueFengshuiResponse)
async def assess_venue_fengshui(
    request: VenueFengshuiRequest,
    service: VenuePlanService = Depends(get_venue_plan_service),
) -> VenueFengshuiResponse:
    return await service.generate_venue_plan(
        user_id=request.user_id,
        image_url=request.image_url,
        user_note=request.user_note,
    )


@router.post("/equipment-detect", response_model=EquipmentDetectResponse)
async def detect_equipment(
    request: EquipmentDetectRequest,
    service: MultimodalService = Depends(get_multimodal_service),
) -> EquipmentDetectResponse:
    return EquipmentDetectResponse(**(await service.detect_equipment(request.image_url)))


@router.post("/body-goal", response_model=BodyGoalResponse)
async def generate_body_goal(
    request: BodyGoalRequest,
    service: MultimodalService = Depends(get_multimodal_service),
) -> BodyGoalResponse:
    return BodyGoalResponse(**(await service.generate_body_goal(request.image_url, request.goal)))


@router.post("/form-check", response_model=FormCheckResponse)
async def check_form(
    request: FormCheckRequest,
    service: MultimodalService = Depends(get_multimodal_service),
) -> FormCheckResponse:
    return FormCheckResponse(
        **(await service.check_form(request.video_url, request.exercise_name))
    )

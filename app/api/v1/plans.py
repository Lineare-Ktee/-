from fastapi import APIRouter, Depends

from app.api.deps import get_plan_service
from app.schemas.plan import TodayPlanRequest, TodayPlanResponse
from app.services.plan_service import PlanService


router = APIRouter()


@router.post("/today", response_model=TodayPlanResponse)
async def generate_today_plan(
    request: TodayPlanRequest,
    service: PlanService = Depends(get_plan_service),
) -> TodayPlanResponse:
    return await service.generate_today_plan(request)


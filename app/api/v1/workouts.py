from fastapi import APIRouter, Depends

from app.api.deps import get_workout_service
from app.schemas.workout import WorkoutCheckinRequest, WorkoutCheckinResponse
from app.services.workout_service import WorkoutService


router = APIRouter()


@router.post("/checkin", response_model=WorkoutCheckinResponse)
async def checkin_workout(
    request: WorkoutCheckinRequest,
    service: WorkoutService = Depends(get_workout_service),
) -> WorkoutCheckinResponse:
    return service.checkin(request)


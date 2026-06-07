from fastapi import APIRouter, Depends, Query

from app.api.deps import get_exercise_service
from app.schemas.exercise import ExerciseListResponse
from app.services.exercise_service import ExerciseService


router = APIRouter()


@router.get("", response_model=ExerciseListResponse)
async def list_exercises(
    muscle_group: str | None = Query(default=None),
    equipment: str | None = Query(default=None),
    service: ExerciseService = Depends(get_exercise_service),
) -> ExerciseListResponse:
    return ExerciseListResponse(items=service.list_exercises(muscle_group, equipment))


from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db_session
from app.schemas.stats import TrainingStatsResponse
from app.services.training_stats_service import TrainingStatsService


router = APIRouter()


@router.get("/{user_id}", response_model=TrainingStatsResponse)
async def get_training_stats(
    user_id: UUID,
    db: Session = Depends(get_db_session),
) -> TrainingStatsResponse:
    """获取用户训练统计数据。"""
    service = TrainingStatsService(db=db)
    return service.get_stats(user_id)

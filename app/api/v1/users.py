from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db_session
from app.schemas.user import UserProfileRequest, UserProfileResponse
from app.services.user_service import UserService


router = APIRouter()


@router.post("/profile", response_model=UserProfileResponse)
async def upsert_profile(
    request: UserProfileRequest,
    db: Session = Depends(get_db_session),
) -> UserProfileResponse:
    """创建或更新用户画像。"""
    service = UserService(db=db)
    return service.create_or_update_profile(request)


@router.get("/{user_id}/profile", response_model=UserProfileResponse)
async def get_profile(
    user_id: UUID,
    db: Session = Depends(get_db_session),
) -> UserProfileResponse:
    """获取用户画像。"""
    service = UserService(db=db)
    profile = service.get_profile(user_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="用户不存在")
    return profile

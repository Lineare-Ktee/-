from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User
from app.schemas.user import UserProfileRequest, UserProfileResponse


class UserService:
    def __init__(self, db: Session):
        self.db = db

    def create_or_update_profile(self, request: UserProfileRequest) -> UserProfileResponse:
        existing = self.db.get(User, request.user_id)

        if existing is not None:
            existing.nickname = request.nickname
            existing.gender = request.gender
            existing.age = request.age
            existing.height_cm = request.height_cm
            existing.weight_kg = request.weight_kg
            existing.goal = request.goal
            existing.experience_level = request.experience_level
            self.db.flush()
            user = existing
        else:
            user = User(
                id=request.user_id,
                nickname=request.nickname,
                gender=request.gender,
                age=request.age,
                height_cm=request.height_cm,
                weight_kg=request.weight_kg,
                goal=request.goal,
                experience_level=request.experience_level,
            )
            self.db.add(user)
            self.db.flush()

        self.db.commit()
        return self._to_response(user)

    def get_profile(self, user_id: UUID) -> UserProfileResponse | None:
        user = self.db.get(User, user_id)
        if user is None:
            return None
        return self._to_response(user)

    def get_profile_dict(self, user_id: UUID) -> dict | None:
        """返回 dict 格式的用户画像，方便 PlanEngine 等消费。"""
        user = self.db.get(User, user_id)
        if user is None:
            return None
        return {
            "user_id": user.id,
            "goal": user.goal,
            "experience_level": user.experience_level,
            "age": user.age,
            "gender": user.gender,
            "height_cm": user.height_cm,
            "weight_kg": user.weight_kg,
        }

    @staticmethod
    def _to_response(user: User) -> UserProfileResponse:
        return UserProfileResponse(
            user_id=user.id,
            nickname=user.nickname,
            gender=user.gender,
            age=user.age,
            height_cm=user.height_cm,
            weight_kg=user.weight_kg,
            goal=user.goal,
            experience_level=user.experience_level,
            created_at=user.created_at,
            updated_at=user.updated_at,
        )

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db_session
from app.engines.plan_engine import PlanEngine
from app.engines.recovery_engine import RecoveryEngine
from app.engines.safety_engine import SafetyEngine
from app.integrations.llm_client import DeepSeekLLMClient, OpenAILLMClient
from app.integrations.vision_client import VisionClient, create_vision_client
from app.integrations.weather_client import AmapWeatherClient
from app.services.encouragement_service import EncouragementService
from app.services.exercise_service import ExerciseService
from app.services.mystic_copy_service import MysticCopyService
from app.services.multimodal_service import MultimodalService
from app.services.plan_service import PlanService
from app.services.rhythm_context_service import RhythmContextService
from app.services.rhythm_service import RhythmService
from app.services.venue_plan_service import VenuePlanService
from app.services.weather_service import WeatherService
from app.services.user_service import UserService
from app.services.workout_history_service import WorkoutHistoryService
from app.services.workout_service import WorkoutService

vision_client = create_vision_client()


def get_llm_client():
    if settings.LLM_PROVIDER == "openai":
        if not settings.OPENAI_API_KEY:
            return None
        return OpenAILLMClient(
            api_key=settings.OPENAI_API_KEY,
            model=settings.OPENAI_MODEL,
            timeout_seconds=settings.OPENAI_TIMEOUT_SECONDS,
            max_retries=settings.OPENAI_MAX_RETRIES,
        )
    if settings.LLM_PROVIDER == "deepseek":
        if not settings.DEEPSEEK_API_KEY:
            return None
        return DeepSeekLLMClient(
            api_key=settings.DEEPSEEK_API_KEY,
            model=settings.DEEPSEEK_MODEL,
            base_url=settings.DEEPSEEK_BASE_URL,
            timeout_seconds=settings.DEEPSEEK_TIMEOUT_SECONDS,
            max_retries=settings.DEEPSEEK_MAX_RETRIES,
        )
    return None


def get_exercise_service(db: Session = Depends(get_db_session)) -> ExerciseService:
    return ExerciseService(db=db)


def get_workout_service(db: Session = Depends(get_db_session)) -> WorkoutService:
    return WorkoutService(db=db)


def get_multimodal_service() -> MultimodalService:
    return MultimodalService(vision_client=vision_client)


def get_weather_service() -> WeatherService:
    if settings.WEATHER_PROVIDER == "amap" and settings.AMAP_API_KEY:
        client = AmapWeatherClient(
            api_key=settings.AMAP_API_KEY,
            base_url=settings.AMAP_API_BASE_URL,
        )
        return WeatherService(amap_client=client)
    return WeatherService()


def get_plan_service(db: Session = Depends(get_db_session)) -> PlanService:
    llm_client = get_llm_client()
    return PlanService(
        plan_engine=PlanEngine(
            exercise_service=ExerciseService(db=db),
            llm_client=llm_client,
        ),
        safety_engine=SafetyEngine(),
        recovery_engine=RecoveryEngine(),
        weather_service=get_weather_service(),
        rhythm_service=RhythmService(llm_client=llm_client),
        encouragement_service=EncouragementService(llm_client=llm_client),
        mystic_copy_service=MysticCopyService(llm_client=llm_client),
        workout_history_service=WorkoutHistoryService(db=db),
        rhythm_context_service=RhythmContextService(),
        multimodal_service=get_multimodal_service(),
        user_service=UserService(db=db),
        db=db,
    )


def get_venue_plan_service(db: Session = Depends(get_db_session)) -> VenuePlanService:
    llm_client = get_llm_client()
    return VenuePlanService(
        plan_engine=PlanEngine(
            exercise_service=ExerciseService(db=db),
            llm_client=llm_client,
        ),
        safety_engine=SafetyEngine(),
        recovery_engine=RecoveryEngine(),
        weather_service=get_weather_service(),
        rhythm_service=RhythmService(llm_client=llm_client),
        encouragement_service=EncouragementService(llm_client=llm_client),
        mystic_copy_service=MysticCopyService(llm_client=llm_client),
        workout_history_service=WorkoutHistoryService(db=db),
        rhythm_context_service=RhythmContextService(),
        multimodal_service=get_multimodal_service(),
        user_service=UserService(db=db),
    )

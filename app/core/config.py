from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "GymAI Coach"
    APP_VERSION: str = "0.1.0"

    DATABASE_URL: str = "postgresql+psycopg://postgres:postgres@localhost:5432/gymai"
    REDIS_URL: str | None = None

    LLM_PROVIDER: str = "mock"
    OPENAI_API_KEY: str | None = None
    OPENAI_MODEL: str = "gpt-4o-mini"
    OPENAI_TIMEOUT_SECONDS: float = 20.0
    OPENAI_MAX_RETRIES: int = 1
    DEEPSEEK_API_KEY: str | None = None
    DEEPSEEK_MODEL: str = "deepseek-chat"
    DEEPSEEK_BASE_URL: str = "https://api.deepseek.com"
    DEEPSEEK_TIMEOUT_SECONDS: float = 20.0
    DEEPSEEK_MAX_RETRIES: int = 1
    VISION_PROVIDER: str = "mock"
    VISION_MODEL: str = "qwen3.5-plus"
    QWEN_VL_API_KEY: str | None = None
    QWEN_VL_BASE_URL: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    WEATHER_PROVIDER: str = "mock"
    AMAP_API_KEY: str | None = None
    AMAP_API_BASE_URL: str = "https://restapi.amap.com/v3/weather"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()

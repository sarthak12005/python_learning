from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "FastAPI Postgres Prod"
    DEBUG: bool = False
    PORT: int = 8000
    DATABASE_URL: str  # Example: postgresql+asyncpg://user:pass@localhost:5432/appdb
    SECRET_KEY: str
    REDIS_URL: str = "redis://localhost:6379/0"
    ARQ_MAX_JOBS: int = 10
    ARQ_JOB_TIMEOUT: int = 300
    ARQ_MAX_TRIES: int = 3
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

@lru_cache
def get_settings() -> Settings:
    return Settings()

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "FastAPI Postgres Prod"
    DEBUG: bool = False
    PORT: int = 8000
    DATABASE_URL: str  # Example: postgresql+asyncpg://user:pass@localhost:5432/appdb
    SECRET_KEY: str
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

@lru_cache
def get_settings() -> Settings:
    return Settings()

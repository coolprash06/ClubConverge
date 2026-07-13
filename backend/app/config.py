import os
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parents[1]
ENV_FILE = BACKEND_DIR / ".env"


class Settings(BaseSettings):
    APP_NAME: str = "ClubConverge"
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "sqlite:///./clubconverge.db",
    )
    CURRENCY: str = "AED"
    MAX_PRACTICAL_CLUB_CONTRIBUTION: int = 2000
    RULE_VERSION: str = "1.0"
    SECRET_KEY: str = os.getenv(
        "SECRET_KEY",
        "supersecret-dev-key-change-in-prod",
    )
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    GROQ_ENABLED: bool = False
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.1-8b-instant"
    GROQ_TIMEOUT_SECONDS: int = 15

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()

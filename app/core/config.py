from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Piazza API"
    debug: bool = False
    database_url: str = "sqlite:///./piazza.db"

    jwt_secret_key: str = "change-me-in-production-use-strong-secret"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 30

    password_hash_algorithm: str = "bcrypt"
    password_hash_rounds: int = 12


@lru_cache
def get_settings() -> Settings:
    return Settings()
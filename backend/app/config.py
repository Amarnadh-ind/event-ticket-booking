"""Application settings, loaded from environment variables / backend/.env."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./ticket_booking.db"

    # No default on purpose: the app must refuse to start with a guessable secret.
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # bcrypt work factor (2^rounds iterations). 12 is a sensible production
    # default; tests drop it to the minimum because hashing strength is not
    # what they verify.
    bcrypt_rounds: int = Field(default=12, ge=4, le=16)

    admin_name: str = "Admin"
    admin_email: str | None = None
    admin_password: str | None = None

    cors_origins: str = "http://localhost:5173"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

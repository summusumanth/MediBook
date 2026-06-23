from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Core
    database_url: str = "postgresql+asyncpg://appuser:apppass@localhost:5432/doctor_agent"
    redis_url: str = "redis://localhost:6379/0"
    app_timezone: str = "Asia/Kolkata"
    cors_origins: str = "http://localhost:5173"

    # LLM + search
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    tavily_api_key: str = ""

    # Security
    jwt_secret: str = "dev-insecure-change-me"
    jwt_algorithm: str = "HS256"
    jwt_ttl_minutes: int = 720
    pii_encryption_key: str = ""  # Fernet key; auto-generated (ephemeral) if blank
    auth_required: bool = False   # set true to enforce OTP/JWT on booking + ws

    # Rate limits
    rate_limit_per_min: int = 60
    book_attempts_per_day: int = 10

    # OTP
    otp_ttl_seconds: int = 300
    otp_length: int = 6

    # Uploads
    upload_dir: str = "uploads"
    upload_max_mb: int = 10

    # Notifications
    sms_provider: str = "console"
    smtp_host: str = ""
    whatsapp_api_key: str = ""

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def agent_enabled(self) -> bool:
        return bool(self.openai_api_key)

    @property
    def search_enabled(self) -> bool:
        return bool(self.tavily_api_key)


@lru_cache
def get_settings() -> Settings:
    return Settings()

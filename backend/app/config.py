from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://wajih:wajih@localhost:5432/wajih"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-6"
    demo_mode: bool = False  # forced on automatically when no API key is set
    jwt_secret: str = "dev-secret-change-me"
    jwt_expires_days: int = 7
    free_tier_daily_ai_calls: int = 20
    cors_origins: str = "http://localhost:5173"


settings = Settings()

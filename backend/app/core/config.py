"""App settings. Values are read from environment variables or the .env file."""
from decimal import Decimal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "iBank"
    database_url: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/ibank_db"
    secret_key: str = "dev-secret-change-me"  # used to sign JWT tokens
    access_token_expire_minutes: int = 30
    max_withdrawal_per_transaction: Decimal = Decimal("50000.00")
    daily_withdrawal_limit: Decimal = Decimal("100000.00")
    cors_origins: str = "http://localhost:3000"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()

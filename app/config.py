from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    anthropic_api_key: SecretStr = SecretStr("")
    primary_model: str = "claude-haiku-5-5"
    fallback_model: str = "claude-sonnet-5-5"
    database_path: str = "bills.db"


settings = Settings()

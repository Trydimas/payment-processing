from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    database_url: str = Field(alias="DATABASE_URL")
    rabbitmq_url: str = Field(alias="RABBITMQ_URL")
    api_key: str = Field(alias="API_KEY")
    webhook_retry_attempts: int = Field(default=3, alias="WEBHOOK_RETRY_ATTEMPTS")
    webhook_retry_delay: int = Field(default=1, alias="WEBHOOK_RETRY_DELAY")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


settings = Settings()
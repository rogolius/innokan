import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "innokan"
    secret_key: str = os.getenv("INNOKAN_SECRET", "innokan-dev-secret-change-me-0123456789abcdef")
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24
    database_url: str = "sqlite:///./innokan.db"
    upload_dir: str = "uploads"
    # Notificări email prin webhook (provider: "none" | "resend" | "sendgrid")
    notify_provider: str = "none"
    notify_api_key: str = ""
    notify_from_email: str = "innokan@innokan.local"
    # Secret pentru webhook-uri incoming (HMAC)
    webhook_secret: str = ""
    # Rate limiting
    rate_limit_enabled: bool = True


settings = Settings()

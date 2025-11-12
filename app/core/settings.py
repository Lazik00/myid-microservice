"""Application settings"""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings"""

    # Database
    DB_USER: str = "myid_user"
    DB_PASSWORD: str = "password"
    DB_NAME: str = "myid_db"
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DATABASE_URL: str = ""

    # Redis
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: Optional[str] = None
    REDIS_DB: int = 0
    REDIS_URL: str = ""

    # MyID OAuth2
    MYID_CLIENT_ID: str
    MYID_CLIENT_SECRET: str
    MYID_AUTHORIZATION_URL: str = "https://sso.egov.uz/sso/oauth/Authorization.do"
    MYID_TOKEN_URL: str = "https://sso.egov.uz/sso/oauth/Authorization.do"
    MYID_API_URL: str = "https://sso.egov.uz/sso/oauth/Authorization.do"
    MYID_REDIRECT_URI: str = "http://localhost:8000/api/v1/callback"

    # Application
    APP_ENV: str = "development"
    APP_DEBUG: bool = True
    SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 30

    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 60
    RATE_LIMIT_BURST: int = 10

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"

    # OAuth Job Settings
    OAUTH_JOB_EXPIRE_MINUTES: int = 10
    OAUTH_JOB_CLEANUP_INTERVAL_MINUTES: int = 60

    # HTTP Client Settings
    HTTP_TIMEOUT: int = 30
    HTTP_MAX_RETRIES: int = 3
    HTTP_RETRY_BACKOFF: float = 0.5

    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "allow"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # Build DATABASE_URL if not provided
        if not self.DATABASE_URL:
            self.DATABASE_URL = (
                f"postgresql+asyncpg://{self.DB_USER}:{self.DB_PASSWORD}"
                f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
            )

        # Build REDIS_URL if not provided
        if not self.REDIS_URL:
            if self.REDIS_PASSWORD:
                self.REDIS_URL = (
                    f"redis://:{self.REDIS_PASSWORD}@{self.REDIS_HOST}:"
                    f"{self.REDIS_PORT}/{self.REDIS_DB}"
                )
            else:
                self.REDIS_URL = (
                    f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"
                )


settings = Settings()

"""
Configuration module using pydantic-settings for environment variables.
"""
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Database Configuration
    DATABASE_URL: str = "postgresql+asyncpg://user:password@db:5432/sales_db"
    
    # Redis Configuration
    REDIS_HOST: str = "redis"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: str = ""
    REDIS_CHANNEL: str = "listing_events"
    
    # Auth Configuration
    AUTH_PUBLIC_KEY_PATH: str = "/app/keys/public.pem"
    AUTH_ALGORITHM: str = "RS256"
    
    # Application Configuration
    APP_NAME: str = "Sales Service"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    
    # API Configuration
    API_V1_PREFIX: str = "/api/v1"
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


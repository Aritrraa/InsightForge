from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import AnyHttpUrl

class Settings(BaseSettings):
    # Base
    ENVIRONMENT: str = "development"
    
    # Auth
    SECRET_KEY: str = "unsafe-default-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 10080
    
    # Encryption
    ENCRYPTION_KEY: str = ""
    
    # DB
    DATABASE_URL: str = "postgresql://postgres:password@localhost/insightforge"
    
    # Providers & Groq resilience controls
    DEFAULT_GROQ_API_KEY: str = ""
    DEFAULT_GEMINI_API_KEY: str = ""
    GROQ_MODEL: str = "qwen/qwen3.8-27b"
    GROQ_MAX_RETRIES: int = 3
    GROQ_BASE_BACKOFF_SECONDS: float = 1.5
    GROQ_MAX_BACKOFF_SECONDS: float = 20.0
    GROQ_SENTIMENT_BATCH_SIZE: int = 25
    GROQ_SENTIMENT_MAX_CONCURRENCY: int = 2
    GROQ_SENTIMENT_BATCH_DELAY_SECONDS: float = 1.0
    
    # Security/CORS
    ALLOWED_ORIGINS: str = "http://localhost:5173,http://localhost:3000"

    # Uploads & Storage
    UPLOAD_DIR: str = "./uploaded_files"
    MAX_FILE_SIZE_MB: int = 50
    STORAGE_BACKEND: str = "local" # local or object
    SUPABASE_URL: str = ""
    SUPABASE_KEY: str = ""
    SUPABASE_BUCKET: str = "files"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="allow"
    )

    def get_allowed_origins(self) -> List[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]

settings = Settings()

# Fast fail on production startup
if settings.ENVIRONMENT == "production":
    if settings.SECRET_KEY == "unsafe-default-secret-key-change-in-production":
        raise ValueError("SECRET_KEY must be set in production")
    if not settings.ENCRYPTION_KEY:
        raise ValueError("ENCRYPTION_KEY must be set in production")
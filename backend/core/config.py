from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class Settings(BaseSettings):
    PROJECT_NAME: str = "Code Surgery Bot"
    DEBUG: bool = True
    
    # Defaults to avoid startup crash
    GCP_PROJECT_ID: str = "placeholder-project"
    GCP_REGION: str = "us-central1"
    DATABASE_URL: str = "sqlite+aiosqlite:///./test.db"
    
    GITHUB_APP_ID: int = 0
    GITHUB_APP_PRIVATE_KEY: str = "placeholder"
    GITHUB_WEBHOOK_SECRET: str = "placeholder"
    GITHUB_CLIENT_ID: str = "placeholder"
    GITHUB_CLIENT_SECRET: str = "placeholder"
    
    WORKER_URL: str = "http://localhost:8081"
    WORKER_SECRET: str = "placeholder"
    HF_TOKEN: Optional[str] = None
    GEMINI_API_KEY: str = "placeholder"
    
    JWT_SECRET: str = "placeholder"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()

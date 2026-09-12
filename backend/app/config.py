import os
from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    PROJECT_NAME: str = "ProjectPulse"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    
    MONGODB_URL: str = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
    DATABASE_NAME: str = os.getenv("DATABASE_NAME", "projectpulse_db")
    USE_MOCK_DB_IF_UNAVAILABLE: bool = os.getenv("USE_MOCK_DB_IF_UNAVAILABLE", "true").lower() in ("true", "1", "yes")
    
    JWT_SECRET: str = os.getenv("JWT_SECRET", "super_secret_projectpulse_jwt_key_2026_cse_aiml")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))
    
    GITHUB_TOKEN: Optional[str] = os.getenv("GITHUB_TOKEN", None)
    FRONTEND_URL: str = os.getenv("FRONTEND_URL", "http://localhost:5173")
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "./uploads")
    
    # AI Health Score Weights (Configurable)
    WEIGHT_MILESTONE: float = 0.25
    WEIGHT_TASK: float = 0.15
    WEIGHT_TIMELINESS: float = 0.15
    WEIGHT_REVIEW: float = 0.15
    WEIGHT_GITHUB: float = 0.15
    WEIGHT_FEEDBACK: float = 0.10
    WEIGHT_ACTIVITY_TREND: float = 0.05
    
    # Health Score Thresholds (Configurable)
    THRESHOLD_HEALTHY: float = 75.0
    THRESHOLD_NEEDS_ATTENTION: float = 50.0

    class Config:
        env_file = ".env"
        extra = "allow"

settings = Settings()

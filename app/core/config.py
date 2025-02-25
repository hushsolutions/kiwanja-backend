from typing import List
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Project Info
    PROJECT_NAME: str = "Kiwanja API"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"

    # Database
    POSTGRES_SERVER: str
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str = ""
    POSTGRES_DB: str
    DATABASE_URL: str = "postgresql://postgres@localhost/kiwanja_db"

    # Security
    SECRET_KEY: str
    ALGORITHM: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # CORS - expects a JSON list (e.g. '["http://localhost:3000","http://localhost:8000"]')
    BACKEND_CORS_ORIGINS: List[str]

    # Redis
    REDIS_HOST: str
    REDIS_PORT: int

    # Use the new Pydantic v2 configuration style
    model_config = {
        # "extra": "allow",
        "case_sensitive": True,
        "env_file": ".env",
    }

    @property
    def REDIS_URL(self) -> str:
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/0"


settings = Settings()

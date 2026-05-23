from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    REDIS_URL: str
    INTERNAL_API_KEY: str
    AUTH_SERVICE_URL: str
    SCORE_SERVICE_URL: str
    SCHOOL_SERVICE_URL: str
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()

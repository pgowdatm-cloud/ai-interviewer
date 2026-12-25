from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    beyond_presence_api_key: str = ""
    database_url: str = "sqlite:///./ai_interviewer.db"
    max_resume_size_mb: int = 5
    cors_origins: str = "http://localhost:8000,http://127.0.0.1:8000"
    interview_question_limit: int = 8


@lru_cache
def get_settings() -> Settings:
    return Settings()

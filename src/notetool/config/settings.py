""" Application settings."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application configuration."""

    # LM Studio
    lm_studio_url: str = "http://localhost:1234"
    lm_studio_model: str = "default"

    # Whisper
    whisper_model: str = "medium"
    whisper_language: str = "fr"

    # Audio
    sample_rate: int = 16000
    chunk_duration_ms: int = 5000

    # Server
    host: str = "127.0.0.1"
    port: int = 8000

    class Config:
        env_prefix = "NOTETOOL_"
        env_file = ".env"


settings = Settings()

import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"

class settings(BaseSettings):
    APP_NAME: str 
    APP_VERSION: str
    OPENAI_API_KEY: str

    FILE_ALLOWED_TYPES :list
    FILE_MAX_SIZE : int
    FILE_DEFAULT_CHUNK_SIZE : int

    MONGODB_URL : str
    MONGO_DATABASE : str

    model_config = SettingsConfigDict(
        env_file=str(ENV_PATH)
    )


def get_settings():
    return settings()
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


# Locate backend/.env relative to this config.py file
BACKEND_DIR = Path(__file__).resolve().parents[1]
ENV_FILE = BACKEND_DIR / ".env"


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://postgres:password@localhost:5432/fra_atlas"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    secret_key: str = "fra-atlas-dev-secret-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 480
    upload_dir: str = str(BACKEND_DIR / "uploads")
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen2.5-coder:3b"
    ocr_languages: str = "eng+hin+tam+tel+mal+kan+ben+mar+ori+guj+pan"

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()

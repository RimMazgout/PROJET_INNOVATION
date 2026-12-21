"""
Application configuration loaded from environment variables.
Uses pydantic-settings so every value is validated at startup.
"""
from functools import lru_cache
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        # Suppress pydantic warning: our fields named model_* are application
        # settings, not pydantic internal model configuration.
        protected_namespaces=("settings_",),
    )

    # Application
    app_env: str = "development"
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    app_debug: bool = True

    # CORS — stored as a comma-separated string in .env, parsed into a list
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    # Database
    database_url: str = "sqlite:///./qc_system.db"

    # File upload
    max_upload_size_bytes: int = 10 * 1024 * 1024  # 10 MB
    allowed_image_types: str = "image/jpeg,image/png,image/webp"

    @property
    def allowed_image_types_list(self) -> List[str]:
        return [t.strip() for t in self.allowed_image_types.split(",") if t.strip()]

    # ML model
    model_weights_path: str = ""
    model_threshold_path: str = ""
    model_img_size: int = 224
    model_confidence_threshold: float = 0.5

    # OCR
    tesseract_cmd: str = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    tessdata_prefix: str = ""
    ocr_languages: str = "fra+eng"

    # Logging
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance. Use as a FastAPI dependency."""
    return Settings()

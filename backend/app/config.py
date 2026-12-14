"""
Application configuration using pydantic-settings.

All settings can be overridden via environment variables or a .env file.
"""

from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    """Application settings with sensible defaults for local development."""

    # Application
    APP_NAME: str = "Visual Product Search API"
    DEBUG: bool = False

    # Database
    DATABASE_URL: str = "sqlite:///./data/products.db"

    # FAISS
    FAISS_INDEX_PATH: str = "data/faiss_index/catalog.index"

    # File uploads
    UPLOAD_DIR: str = "uploads"
    MAX_UPLOAD_SIZE_MB: int = 10

    # Admin API key, sent as the X-Admin-Key header. Empty = admin routes disabled.
    ADMIN_API_KEY: str = ""

    # CLIP model (used if USE_OPEN_CLIP is False)
    CLIP_MODEL: str = "openai/clip-vit-base-patch32"

    # OpenCLIP settings
    USE_OPEN_CLIP: bool = True
    CLIP_MODEL_NAME: str = "ViT-B-32"
    CLIP_PRETRAINED_BASE: str = "openai"
    CLIP_LORA_DIR: str = "data/clip_lora_finetuned"

    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
    ]

    # Search defaults
    DEFAULT_TOP_K: int = 10
    MAX_TOP_K: int = 50
    DEFAULT_IMAGE_WEIGHT: float = 0.7

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()

"""
Magari AiGENT Configuration Settings

Environment-based configuration using Pydantic Settings.
"""

from functools import lru_cache
from typing import List, Optional
from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    # Application
    APP_NAME: str = "Magari AiGENT"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://magari:magari_secret_2024@localhost:5432/magari_db"
    DB_POOL_SIZE: int = 30
    DB_MAX_OVERFLOW: int = 10
    DB_POOL_RECYCLE: int = 3600

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # JWT Authentication
    SECRET_KEY: str = "magari-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Ollama LLM
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.1:8b"
    OLLAMA_EMBED_MODEL: str = "nomic-embed-text"

    # ChromaDB Vector Store
    CHROMADB_PERSIST_DIR: str = "./chromadb_data"
    CHROMADB_COLLECTION_NAME: str = "magari_knowledge"

    # RAG Settings
    RAG_CHUNK_SIZE: int = 500
    RAG_CHUNK_OVERLAP: int = 50
    RAG_RERANK_TOP_K: int = 5
    RAG_CONFIDENCE_THRESHOLD: float = 0.75
    RAG_TOP_K: int = 5
    BM25_WEIGHT: float = 0.3
    VECTOR_WEIGHT: float = 0.7

    # Document Storage
    DOCUMENT_STORE_DIR: str = "./document_store"
    MAX_UPLOAD_SIZE_MB: int = 50

    # Knowledge Brains
    ENABLED_BRAINS: List[str] = ["product", "materials", "ergonomics", "design", "sops", "training"]

    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:3001",
        "http://localhost:3002",
        "http://localhost:3003",
        "http://localhost:3004",
        "http://localhost:3005",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:3005",
        "https://magari.xappy.io",
        "https://api.magari.xappy.io",
    ]

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v

    @field_validator("ENABLED_BRAINS", mode="before")
    @classmethod
    def parse_enabled_brains(cls, v):
        if isinstance(v, str):
            return [b.strip() for b in v.split(",")]
        return v

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"

    @property
    def is_development(self) -> bool:
        return self.ENVIRONMENT == "development"

    @model_validator(mode="after")
    def validate_production_settings(self):
        if self.is_production:
            if self.SECRET_KEY == "magari-secret-key-change-in-production":
                raise ValueError("SECRET_KEY must be changed in production")
        return self

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()


settings = get_settings()

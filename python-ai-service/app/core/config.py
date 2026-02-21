"""
Application Configuration
"""
from typing import List
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings"""

    # Environment
    environment: str = "development"
    debug: bool = False

    # API
    api_key: str = "your-api-key"

    # Database
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "customai"
    postgres_user: str = "customai_user"
    postgres_password: str = "secure_password"

    # Redis
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_password: str = ""

    # ChromaDB
    chroma_host: str = "localhost"
    chroma_port: int = 8000

    # Models - RENAMED to avoid conflict
    models_path: str = "/app/models"  # Changed from model_path
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"

    # LLM Provider
    llm_provider: str = "ollama"  # local | template | openai | anthropic | ollama
    llm_timeout_seconds: float = 180.0
    local_llm_model: str = "google/flan-t5-small"
    local_llm_input_tokens: int = 420
    local_llm_max_new_tokens: int = 320
    local_llm_context_chars: int = 6000

    # OpenAI
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_base_url: str = "https://api.openai.com/v1"

    # Anthropic
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-3-5-sonnet-20241022"
    anthropic_base_url: str = "https://api.anthropic.com/v1"

    # Ollama
    ollama_base_url: str = "http://ollama:11434"
    ollama_model: str = "qwen2.5:3b"
    ollama_num_ctx: int = 8192
    ollama_num_predict: int = 700
    ollama_top_p: float = 0.9
    ollama_top_k: int = 40
    ollama_repeat_penalty: float = 1.1

    # Storage
    storage_path: str = "/app/storage"
    documents_path: str = "/app/storage/documents"

    # Processing
    chunk_size: int = 512
    chunk_overlap: int = 50
    max_chunks_per_document: int = 1000

    # RAG Settings
    top_k_results: int = 5
    similarity_threshold: float = 0.7

    # Web Crawling
    max_crawl_depth: int = 3
    max_pages_per_crawl: int = 50
    crawl_delay: float = 1.0

    # Rate Limiting
    rate_limit_per_minute: int = 60

    # CORS
    cors_origins: List[str] = ["*"]

    # Logging
    log_level: str = "INFO"

    @property
    def database_url(self) -> str:
        return f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"

    @property
    def sync_database_url(self) -> str:
        return f"postgresql://{self.postgres_user}:{self.postgres_password}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"

    @property
    def redis_url(self) -> str:
        if self.redis_password:
            return f"redis://:{self.redis_password}@{self.redis_host}:{self.redis_port}/0"
        return f"redis://{self.redis_host}:{self.redis_port}/0"

    @property
    def chroma_url(self) -> str:
        return f"http://{self.chroma_host}:{self.chroma_port}"

    class Config:
        env_file = ".env"
        case_sensitive = False
        # Fix the warning about model_ namespace
        protected_namespaces = ('settings_',)


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

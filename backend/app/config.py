from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "RAG Chatbot API"
    debug: bool = False

    database_url: str = "postgresql+asyncpg://rag:rag@localhost:5432/ragchat"

    openai_api_key: str = ""
    # OpenAI-compatible API base (e.g. Vocareum: https://openai.vocareum.com/v1). Empty = default api.openai.com.
    openai_base_url: str = ""
    openai_chat_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    # Some OpenAI-compatible servers error on large or multi-string embedding requests.
    openai_embedding_batch_size: int = 16
    # Chroma add() can fail on very large single calls on some versions.
    chroma_add_batch_size: int = 64

    chroma_host: str = "localhost"
    chroma_port: int = 8000
    chroma_collection: str = "document_chunks"

    upload_dir: str = "./uploads"
    chunk_size: int = 1000
    chunk_overlap: int = 200
    rag_top_k: int = 5

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"


@lru_cache
def get_settings() -> Settings:
    return Settings()

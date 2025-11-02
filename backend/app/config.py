from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # OpenAI Configuration
    openai_api_key: str
    embedding_model: str = "text-embedding-3-small"
    chat_model: str = "gpt-4o-mini"

    # Qdrant Configuration
    qdrant_host: str = "localhost"
    qdrant_port: int = 6333
    qdrant_collection: str = "documents"

    # MongoDB Configuration
    mongo_host: str = "localhost"
    mongo_port: int = 27017
    mongo_username: str = "admin"
    mongo_password: str = "password"
    mongo_database: str = "rag_chatbot"

    # Document Processing
    documents_path: str = "/app/documents"
    chunk_size: int = 1000
    chunk_overlap: int = 200

    # RAG Configuration
    top_k_results: int = 5
    temperature: float = 0.7
    max_tokens: int = 1000

    class Config:
        env_file = "../.env"  # Look for .env in parent directory
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    return Settings()

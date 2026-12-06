<<<<<<< HEAD
from functools import lru_cache
from pathlib import Path

from langchain.embeddings import init_embeddings
from langchain_core.embeddings import Embeddings
from pydantic_settings import BaseSettings, SettingsConfigDict
from qdrant_client import QdrantClient

# api/.env
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="CLAUSE_", env_file=ENV_FILE, extra="ignore"
    )

    # App
    app_name: str = "Clause"
    data_path: str = "data/shop_handbook.pdf"

    # Chat model
    chat_provider: str = "ollama"
    chat_model: str = "gemma3:1b"
    chat_temperature: float = 0.1
    chat_api_key: str = ""

    # Embeddings
=======
from pathlib import Path
from functools import  lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from langchain.embeddings import init_embeddings
from langchain_core.embeddings import Embeddings
from qdrant_client import QdrantClient

#api/env
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix = "RAG+",
        env_file=ENV_FILE,
        extra = "ignore",
        env_file_encoding="utf-8"
    )

    #APP
    app_name: str = "Clause"
    data_path: str = "data/shop_handbook.pdf"

    #Chat
    chat_model: str = "gemma3:1b"
    chat_provider: str = "ollama"
    chat_temperature: float = 0.1

    #Embeding
>>>>>>> d85e069b7760fac2c1aa75b48a0385d6e724d250
    embed_provider: str = "ollama"
    embed_model: str = "nomic-embed-text:latest"
    embed_dim: int = 768

<<<<<<< HEAD
    # Indexing
    chunk_size: int = 600
    chunk_overlap: int = 100

    # Retrieval
    top_k: int = 3
    score_threshold: float = 0.5

    # Agent limits (per question)
    max_model_calls: int = 5
    max_tool_calls: int = 4

    # Memory: summarize old messages when the conversation gets long
    summary_trigger_tokens: int = 3000
    summary_keep_messages: int = 10

    # Qdrant
    collection_name: str = "shop_handbook"
    qdrant_path: str = "./vector_stores"
    qdrant_url: str | None = None

    # Prompts
    system_prompt_version: str = "v1"

    database_uri: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()


def get_embeddings(settings: Settings) -> Embeddings:
    return init_embeddings(
        model=settings.embed_model,
        provider=settings.embed_provider,
    )


def get_qdrant_client(settings: Settings) -> QdrantClient:
    if settings.qdrant_url:
        return QdrantClient(url=settings.qdrant_url)
    return QdrantClient(path=settings.qdrant_path)
=======
    #Indexing
    chunk_size: int = 600
    chunk_overlap: int = 100

    #Retrieval
    top_k: int = 3
    threshold_score: float = 0.5
    
    #Qdrant
    collection: str = "shop_handbook"  #table
    qdrant_data: str = "./qdrant_data" #vectorStore
    qdrant_url: str | None = None

    #Prompts
    system: str = (
        "You are helpful Clause shop assisstant."
        "Answer only from the context provided."
    )

@lru_cache
def get_settings():
    return Settings()

def get_embeddings(settings: Settings) -> Embeddings:
    return init_embeddings(
        model=settings.embed_model,
        provider=settings.embed_provider
    )

def get_qdrant_client(settings: Settings) -> QdrantClient:
    return QdrantClient(
        path=settings.qdrant_data
    )

    
>>>>>>> d85e069b7760fac2c1aa75b48a0385d6e724d250

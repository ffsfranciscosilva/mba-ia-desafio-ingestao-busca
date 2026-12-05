"""Configuração compartilhada entre a ingestão (ingest.py) e a busca (search.py)."""

import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings
from langchain_postgres import PGVector

# Raiz do projeto: permite rodar os scripts de qualquer diretório.
PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")

# Variáveis necessárias para conectar ao vector store (ingestão e busca).
VECTOR_STORE_ENV_VARS = (
    "OPENAI_API_KEY",
    "OPENAI_EMBEDDING_MODEL",
    "DATABASE_URL",
    "PG_VECTOR_COLLECTION_NAME",
)


def require_env(*names: str) -> None:
    """Lança RuntimeError listando as variáveis de ambiente não definidas."""
    missing = [name for name in names if not os.getenv(name)]
    if missing:
        raise RuntimeError(f"Variáveis de ambiente não definidas: {', '.join(missing)}")


def get_vector_store(pre_delete_collection: bool = False) -> PGVector:
    """PGVector configurado pelo .env.

    Ingestão e busca usam esta mesma função: assim o modelo de embeddings, a
    collection e o formato dos metadados são sempre os mesmos nos dois lados.
    """
    return PGVector(
        embeddings=OpenAIEmbeddings(model=os.getenv("OPENAI_EMBEDDING_MODEL")),
        collection_name=os.getenv("PG_VECTOR_COLLECTION_NAME"),
        connection=os.getenv("DATABASE_URL"),
        use_jsonb=True,
        pre_delete_collection=pre_delete_collection,
    )

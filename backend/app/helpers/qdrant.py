"""Lazy Qdrant access.

The client is created on first use rather than at import time so the API can
boot — and resume screening can run — without a vector store available.
"""

from functools import lru_cache
from typing import Any

from app.core.config import settings


class VectorStoreUnavailable(RuntimeError):
    """Raised when vector-store features are requested but not configured."""


@lru_cache
def get_client() -> Any:
    if not settings.qdrant_enabled:
        raise VectorStoreUnavailable(
            "Qdrant is disabled. Set QDRANT_ENABLED=true to enable resume indexing."
        )

    try:
        from qdrant_client import QdrantClient
    except ImportError as exc:  # pragma: no cover - depends on install profile
        raise VectorStoreUnavailable(
            "qdrant-client is not installed. Install it to enable resume indexing."
        ) from exc

    return QdrantClient(
        host=settings.qdrant_host,
        port=settings.qdrant_port,
    )


@lru_cache
def get_vectorstore() -> Any:
    """Return a LangChain vector store bound to the resumes collection."""
    try:
        from langchain_huggingface import HuggingFaceEmbeddings
        from langchain_qdrant import QdrantVectorStore
    except ImportError as exc:  # pragma: no cover - depends on install profile
        raise VectorStoreUnavailable(
            "langchain-qdrant is not installed. Install it to enable resume indexing."
        ) from exc

    return QdrantVectorStore(
        client=get_client(),
        collection_name=settings.qdrant_collection,
        embedding=HuggingFaceEmbeddings(model_name=settings.embedding_model),
    )

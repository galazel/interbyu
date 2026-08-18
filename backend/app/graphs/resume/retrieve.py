import logging

from langchain_core.documents import Document

from app.core.config import settings
from app.graphs.resume.resume_state import ResumeState
from app.helpers.qdrant import VectorStoreUnavailable, get_client

logger = logging.getLogger(__name__)


def retrieve(state: ResumeState) -> dict:
    """Read back this resume's chunks, scoped to the owning user and resume."""
    if not state.get("indexed"):
        return {"retrieved_documents": []}

    try:
        from qdrant_client.models import FieldCondition, Filter, MatchValue

        client = get_client()
    except (VectorStoreUnavailable, ImportError) as exc:
        logger.warning("Skipping resume retrieval: %s", exc)
        return {"retrieved_documents": []}

    points, _ = client.scroll(
        collection_name=settings.qdrant_collection,
        scroll_filter=Filter(
            must=[
                FieldCondition(
                    key="metadata.user_id",
                    match=MatchValue(value=state["user_id"]),
                ),
                FieldCondition(
                    key="metadata.resume_id",
                    match=MatchValue(value=state["resume_id"]),
                ),
            ]
        ),
        with_payload=True,
        with_vectors=False,
        limit=100,
    )

    documents = [
        Document(
            page_content=point.payload["page_content"],
            metadata=point.payload.get("metadata", {}),
        )
        for point in points
    ]

    return {"retrieved_documents": documents}

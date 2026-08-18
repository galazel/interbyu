import logging

from app.graphs.resume.resume_state import ResumeState
from app.helpers.qdrant import VectorStoreUnavailable, get_vectorstore

logger = logging.getLogger(__name__)


def save_document(state: ResumeState) -> dict:
    """Persist resume chunks to the vector store.

    Every chunk is stamped with user_id and resume_id. Without them, retrieval
    cannot be scoped and one applicant's chunks could surface in another's
    context.
    """
    user_id = state["user_id"]
    resume_id = state["resume_id"]

    chunks = state["chunks"]

    for chunk in chunks:
        chunk.metadata["user_id"] = user_id
        chunk.metadata["resume_id"] = resume_id

    try:
        get_vectorstore().add_documents(chunks)
    except VectorStoreUnavailable as exc:
        # Screening does not depend on the vector store. Indexing only feeds
        # later question generation, so degrade instead of failing the request.
        logger.warning("Skipping resume indexing: %s", exc)
        return {"indexed": False}

    return {"indexed": True}

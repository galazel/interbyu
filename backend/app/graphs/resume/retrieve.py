from qdrant_client.models import (
    Filter,
    FieldCondition,
    MatchValue,
)
from langchain_core.documents import Document

from app.helpers.qdrant import client
from app.graphs.resume.resume_state import ApplicantState


def retrieve(state: ApplicantState):

    points, _ = client.scroll(
        collection_name="resumes",
        scroll_filter=Filter(
            must=[
                FieldCondition(
                    key="metadata.applicant_id",
                    match=MatchValue(
                        value=state["applicant"].id
                    )
                )
            ]
        ),
        with_payload=True,
        with_vectors=False,
        limit=100,
    )

    documents = []

    for point in points:
        payload = point.payload

        documents.append(
            Document(
                page_content=payload["page_content"],
                metadata=payload["metadata"],
            )
        )

    return {
        "retrieved_documents": documents
    }
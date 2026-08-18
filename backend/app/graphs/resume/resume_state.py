from typing import TypedDict

from langchain_core.documents import Document

from app.schemas.analyze_response import ResumeAnalyzeResponse
from app.schemas.applicant_details import ApplicantDetail
from app.schemas.coaching import CoachingPlan


class ResumeState(TypedDict, total=False):
    """State for the resume screening graph.

    Only serializable values live here. Vector-store clients are resolved from
    app.helpers.qdrant at node level so the state can be checkpointed.
    """

    # Identity — used to scope retrieval so one applicant can never read another's chunks.
    user_id: str
    resume_id: str

    # Input
    applicant: ApplicantDetail
    resume_path: str
    resume_filename: str

    # Document pipeline
    documents: list[Document]
    chunks: list[Document]
    retrieved_documents: list[Document]
    indexed: bool

    # Results
    analysis: ResumeAnalyzeResponse
    is_qualified: bool
    coaching: CoachingPlan


# Backwards-compatible alias: some modules import ApplicantState
ApplicantState = ResumeState

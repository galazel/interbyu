from typing import TypedDict

from langchain_core.documents import Document
from langchain_community.vectorstores import FAISS

from app.schemas.applicant_details import ApplicantDetail


class ApplicantState(TypedDict, total=False):
    applicant: ApplicantDetail
    is_qualified: bool

    documents: list[Document]
    chunks: list[Document]

    vectorstore: FAISS

    retrieved_documents: list[Document]

    answer: str


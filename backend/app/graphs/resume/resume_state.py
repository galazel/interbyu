from typing import TypedDict

from langchain_core.documents import Document
from langchain_community.vectorstores import FAISS

from app.schemas.applicant_details import ApplicantDetail
from app.schemas.criteria import CriteriaResponse
from app.schemas.question_response import QuestionResponse


class ResumeState(TypedDict, total=False):
    applicant: ApplicantDetail

    documents: list[Document]

    chunks: list[Document]

    vectorstore: FAISS

    retrieved_documents: list[Document]

    questions: QuestionResponse

    criteria: CriteriaResponse
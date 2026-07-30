from langgraph.graph import MessagesState
from langchain_core.documents import Document
from langchain_community.vectorstores import FAISS

from app.schemas.applicant_details import ApplicantDetail
from app.schemas.criteria import CriteriaResponse
from app.schemas.question_response import QuestionResponse
from app.schemas.evaluation_response import EvaluationResponse


class MainState(MessagesState):
    # Applicant
    applicant: ApplicantDetail

    # Resume Processing
    documents: list[Document]
    chunks: list[Document]
    vectorstore: FAISS
    retrieved_documents: list[Document]

    # Interview Preparation
    questions: QuestionResponse
    criteria: CriteriaResponse

    # Interview
    current_question_index: int
    current_answer: str

    # Evaluation
    evaluations: list[EvaluationResponse]

    # Final Result
    overall: float
    feedback: str | None
    is_pass: bool
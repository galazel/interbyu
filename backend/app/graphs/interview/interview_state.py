from langgraph.graph import MessagesState

from langchain_community.vectorstores import FAISS

from app.schemas.applicant_details import ApplicantDetail
from app.schemas.criteria import CriteriaResponse
from app.schemas.question_response import QuestionResponse
from app.schemas.evaluation_response import EvaluationResponse


class InterviewState(MessagesState):
    # Applicant Information
    applicant: ApplicantDetail

    # RAG
    vectorstore: FAISS

    # Interview Preparation
    questions: QuestionResponse

    criteria: CriteriaResponse

    # Interview Progress
    current_question_index: int

    # Applicant answer from Speech-to-Text
    current_answer: str

    # AI Interviewer Response
    current_response: str

    # Text-to-Speech
    speech_text: str

    audio_path: str

    # Evaluation
    evaluations: list[EvaluationResponse]
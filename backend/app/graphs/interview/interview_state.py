"""State for the interview preparation graph.

Deliberately holds no vector-store client and no conversation. The earlier
version typed a FAISS handle straight into state, which made the state
unserializable and tied the interview to a vector store we no longer use.

The running interview is not a graph: it is a row in `interview_sessions` plus
its messages. A candidate can close the tab between questions, so the
transcript has to survive in the database rather than in process memory.
"""

from typing import TypedDict

from app.schemas.criteria import EvaluationCriterion
from app.schemas.job_details import JobDetail
from app.schemas.question_response import GeneratedQuestion


class InterviewPrepState(TypedDict, total=False):
    # Input
    job: JobDetail
    resume_excerpt: str
    difficulty: str
    question_count: int

    # Output
    questions: list[GeneratedQuestion]
    criteria: list[EvaluationCriterion]


# The legacy name, kept so nothing that still imports it breaks on import.
InterviewState = InterviewPrepState

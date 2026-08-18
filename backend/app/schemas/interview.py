"""Interview API contract.

The interview is turn-based over REST: the client asks for the current
question, submits an answer, and receives the next question plus the feedback
for the turn it just finished. Session state lives in the database, not in a
graph checkpointer — a candidate may close the tab mid-interview and come back.

Audio is an optional layer over the same endpoints. `question_audio_text` is
what a TTS voice should read; an answer may arrive as text or as an audio file
that is transcribed server-side. Neither is required for the flow to work.
"""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field

from app.schemas.criteria import EvaluationCriterion
from app.schemas.evaluation_response import EvaluationResponse

InterviewStatus = Literal["created", "in_progress", "completed", "abandoned"]


class InterviewQuestion(BaseModel):
    index: int = Field(description="0-based position of this question.")
    question: str
    kind: str = Field(
        default="general",
        description="behavioral, technical, situational or general.",
    )


class StartInterviewRequest(BaseModel):
    """Start (or retry) an interview for a job the user has screened against."""

    job_id: str = Field(min_length=1, max_length=255)

    resume_id: Optional[str] = Field(
        default=None,
        description=(
            "Resume to interview against. Defaults to the user's latest resume. "
            "The candidate's own id is never read from the client."
        ),
    )

    difficulty: Optional[Literal["easy", "standard", "hard"]] = Field(
        default=None,
        description="Defaults to the difficulty implied by the job's seniority.",
    )


class TurnFeedback(BaseModel):
    """Per-question feedback, returned as soon as the turn is scored."""

    turn_index: int
    evaluation: EvaluationResponse


class InterviewTurnResponse(BaseModel):
    """The state of the interview after a turn is submitted."""

    session_id: str
    status: InterviewStatus

    question: Optional[InterviewQuestion] = Field(
        default=None,
        description="The question now awaiting an answer. Null once completed.",
    )

    question_audio_text: Optional[str] = Field(
        default=None,
        description="What a TTS voice should read. Null when audio is disabled.",
    )

    transcript_of_answer: Optional[str] = Field(
        default=None,
        description=(
            "The text an audio answer was transcribed to. Returned so the "
            "candidate can see what was heard before it is scored."
        ),
    )

    feedback: Optional[TurnFeedback] = Field(
        default=None,
        description="Scoring for the answer just submitted.",
    )

    answered_count: int = 0
    total_questions: int = 0


class SubmitAnswerRequest(BaseModel):
    answer: str = Field(
        min_length=1,
        max_length=20_000,
        description="The candidate's typed answer. Omit when submitting audio.",
    )


class LearningResource(BaseModel):
    step: int
    goal: str
    why: str = Field(description="Which weakness in this interview this addresses.")
    estimated_weeks: int = Field(ge=0)


class InterviewSummary(BaseModel):
    """Narrative half of the final result. Scores are computed, not generated."""

    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    recommendation: str = Field(
        description="Direct, honest guidance on what to do before the real interview."
    )
    learning_path: list[LearningResource] = Field(default_factory=list)


class InterviewResult(BaseModel):
    """Final scored outcome of one attempt."""

    session_id: str
    attempt_number: int
    status: InterviewStatus

    overall_score: float = Field(ge=0, le=100)
    technical_score: Optional[float] = None
    communication_score: Optional[float] = None
    confidence_score: Optional[float] = None
    problem_solving_score: Optional[float] = None

    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    recommendation: Optional[str] = None
    learning_path: list[LearningResource] = Field(default_factory=list)

    criterion_scores: list[dict] = Field(
        default_factory=list,
        description="Weighted average per criterion across every answered question.",
    )

    turns: list[TurnFeedback] = Field(
        default_factory=list,
        description="Per-question breakdown, in order.",
    )

    answered_count: int = 0
    total_questions: int = 0

    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None


class InterviewSessionSummary(BaseModel):
    """One row in the attempt history."""

    session_id: str
    job_id: str
    job_title: str
    company: str
    attempt_number: int
    status: InterviewStatus
    overall_score: Optional[float] = None
    answered_count: int = 0
    total_questions: int = 0
    created_at: datetime
    ended_at: Optional[datetime] = None


class InterviewPreparation(BaseModel):
    """What the prepare graph produces for a session."""

    questions: list[InterviewQuestion]
    criteria: list[EvaluationCriterion]
    difficulty: str

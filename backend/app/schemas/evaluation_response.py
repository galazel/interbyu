from pydantic import BaseModel, Field


class CriterionScore(BaseModel):
    criterion: str = Field(
        description="Name of the evaluation criterion."
    )

    weight: int = Field(
        description="Maximum weight assigned to this criterion."
    )

    score: float = Field(
        description="Score awarded for this criterion."
    )

    feedback: str = Field(
        description="Reason why this score was given."
    )


class EvaluationResponse(BaseModel):
    question: str = Field(
        description="The interview question."
    )

    applicant_answer: str = Field(
        description="The applicant's response."
    )

    criterion_scores: list[CriterionScore] = Field(
        description="Scores for each evaluation criterion."
    )

    total_score: float = Field(
        description="Total score for this interview question."
    )

    strengths: list[str] = Field(
        description="Strengths demonstrated in the applicant's answer."
    )

    weaknesses: list[str] = Field(
        description="Weaknesses identified in the applicant's answer."
    )

    suggestions: list[str] = Field(
        description="Recommendations for improving the answer."
    )

    overall_feedback: str = Field(
        description="Overall evaluation for this question."
    )

    passed: bool = Field(
        description="Whether the applicant met the expected standard for this question."
    )

    scored: bool = Field(
        default=True,
        description=(
            "False only when the evaluator was unavailable and this turn could "
            "not be assessed. Set by the server, never by the model — such turns "
            "are excluded from the overall score instead of counting as zero."
        ),
    )
from pydantic import BaseModel, Field


class EvaluationCriterion(BaseModel):
    criterion: str = Field(
        description=(
            "The name of the evaluation criterion or competency being assessed. "
            "Examples include Technical Knowledge, Problem Solving, Communication Skills, "
            "System Design, Teamwork, Leadership, and Critical Thinking."
        )
    )

    description: str = Field(
        description=(
            "A detailed explanation of what the evaluator should assess under this criterion. "
            "Describe the expected behaviors, knowledge, or skills that demonstrate strong performance."
        )
    )

    weight: int = Field(
        ge=0,
        le=100,
        description=(
            "The percentage weight assigned to this criterion. "
            "A higher weight indicates that this criterion is more important when calculating "
            "the applicant's final interview score. "
            "The sum of all criterion weights should equal exactly 100."
        )
    )


class CriteriaResponse(BaseModel):
    criteria: list[EvaluationCriterion]
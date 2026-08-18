from typing import List, Literal

from pydantic import BaseModel, Field


class SkillGap(BaseModel):
    skill: str = Field(description="The missing skill or qualification.")

    severity: Literal["blocking", "important", "nice_to_have"] = Field(
        description=(
            "blocking: the application is very unlikely to progress without it. "
            "important: a noticeable disadvantage. "
            "nice_to_have: a differentiator only."
        )
    )

    how_to_close: str = Field(
        description=(
            "A specific first project or milestone that proves this skill. "
            "Name the thing to build or do. "
            "NEVER write generic advice such as 'take an online course', "
            "'attend workshops', or 'study the fundamentals'."
        )
    )


class ResumeImprovement(BaseModel):
    section: str = Field(
        description="Resume section to change, e.g. Experience, Skills, Summary."
    )

    issue: str = Field(
        description=(
            "How this section under-sells experience the applicant ALREADY has. "
            "Not a missing skill — those belong in skill_gaps."
        )
    )

    suggestion: str = Field(
        description=(
            "A concrete rewrite of existing material, ideally quoting a before "
            "and after. NEVER suggest adding a skill, tool or experience the "
            "applicant does not actually have."
        )
    )


class LearningStep(BaseModel):
    step: int = Field(description="1-based ordering of this step.")

    goal: str = Field(description="What the applicant should achieve.")

    estimated_weeks: int = Field(
        ge=0,
        description="Realistic effort estimate in weeks."
    )


class CoachingPlan(BaseModel):
    """Guidance returned when an applicant does not pass resume screening."""

    summary: str = Field(
        description="A direct, honest summary of why the applicant fell short."
    )

    skill_gaps: List[SkillGap] = Field(default_factory=list)

    resume_improvements: List[ResumeImprovement] = Field(default_factory=list)

    learning_path: List[LearningStep] = Field(default_factory=list)

    encouragement: str = Field(
        description="A short, honest closing note. Encouraging without overpromising."
    )

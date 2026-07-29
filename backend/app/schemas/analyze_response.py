from enum import Enum
from typing import List

from pydantic import BaseModel, Field, ConfigDict


class QualificationStatus(str, Enum):
    QUALIFIED = "Qualified"
    NOT_QUALIFIED = "Not Qualified"


class ResumeAnalyzeResponse(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    qualified: bool

    status: QualificationStatus

    overall_match_score: float = Field(
        ge=0,
        le=100,
        description="Overall ATS match score from 0 to 100."
    )

    strengths: List[str] = Field(
        default_factory=list,
        min_length=1,
        description="Evidence-based strengths relevant to the job."
    )

    weaknesses: List[str] = Field(
        default_factory=list
    )

    matched_skills: List[str] = Field(
        default_factory=list
    )

    missing_required_skills: List[str] = Field(
        default_factory=list
    )

    missing_preferred_skills: List[str] = Field(
        default_factory=list
    )

    relevant_experience: List[str] = Field(
        default_factory=list
    )

    missing_requirements: List[str] = Field(
        default_factory=list
    )

    feedback: str = Field(
        min_length=50,
        max_length=2000,
        description="Professional explanation of the hiring decision."
    )
from typing import Optional

from pydantic import BaseModel, Field

from app.schemas.analyze_response import ResumeAnalyzeResponse
from app.schemas.coaching import CoachingPlan


class ScreeningResponse(BaseModel):
    """Result of a resume screening run.

    `coaching` is populated only when the applicant did not pass. `indexed`
    reports whether the resume was written to the vector store — screening does
    not require it.
    """

    resume_id: str
    qualified: bool
    analysis: ResumeAnalyzeResponse
    coaching: Optional[CoachingPlan] = None
    indexed: bool = False

    simulation_id: Optional[str] = Field(
        default=None,
        description=(
            "The preparation journey this screening belongs to. Populated only "
            "when the screening was tied to a stored job and a signed-in user; "
            "an anonymous, ad-hoc screening has nothing to hang off."
        ),
    )

    practice_anyway: bool = Field(
        default=True,
        description=(
            "Always true. A rejected applicant is never blocked from "
            "interviewing — the practice is the product, and the coaching plan "
            "is advice rather than a gate."
        ),
    )

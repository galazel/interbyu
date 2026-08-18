import json
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status
from pydantic import ValidationError
from sqlalchemy import select

from app.auth.dependencies import DbSession, OptionalUser
from app.db.models import ExternalJob
from app.helpers.ai_errors import AIProviderUnavailable
from app.schemas.applicant_details import ApplicantDetail
from app.schemas.screening_response import ScreeningResponse
from app.services.jobs.normalization import to_job_detail
from app.services.resume import (
    ResumeTooLarge,
    UnsupportedResumeType,
    screen_resume,
)

router = APIRouter(prefix="/api/resumes", tags=["resumes"])

# Used only to scope vector-store retrieval for a screening that is not tied to
# an account. It is never written to a row and never trusted as an identity.
ANONYMOUS_USER_ID = "anonymous"


@router.post(
    "/screen",
    response_model=ScreeningResponse,
    status_code=status.HTTP_200_OK,
    summary="Screen a resume against a job posting",
)
async def screen(
    session: DbSession,
    user: OptionalUser,
    resume: UploadFile = File(..., description="Resume as PDF or DOCX"),
    applicant: str = Form(
        ...,
        description="JSON-encoded ApplicantDetail, including job_applied_details",
    ),
    job_id: Optional[str] = Form(
        None,
        description=(
            "A job already stored by the jobs API. When supplied together with "
            "an identified user, the screening is remembered and can be "
            "interviewed against; otherwise it is a one-shot."
        ),
    ),
) -> ScreeningResponse:
    """Run ATS-style screening.

    Returns the full analysis in both outcomes. When the applicant does not
    pass, the response also carries a coaching plan with skill gaps, resume
    rewrites and a learning path — never a block on practising anyway.
    """
    try:
        applicant_detail = ApplicantDetail.model_validate(json.loads(applicant))
    except json.JSONDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"`applicant` is not valid JSON: {exc.msg}",
        ) from exc
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=exc.errors(include_url=False),
        ) from exc

    job = None
    if job_id:
        job = await session.scalar(select(ExternalJob).where(ExternalJob.id == job_id))
        if job is None:
            job = await session.scalar(
                select(ExternalJob).where(ExternalJob.external_job_id == job_id)
            )
        if job is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Job not found."
            )

        # The stored posting is the authority once we have one. Job details
        # supplied in the form are the client's copy and must not be able to
        # change what the candidate is actually screened against.
        applicant_detail = applicant_detail.model_copy(
            update={"job_applied_details": to_job_detail(job)}
        )

    try:
        return await screen_resume(
            upload=resume,
            applicant=applicant_detail,
            user_id=user.id if user else ANONYMOUS_USER_ID,
            session=session,
            user=user,
            job=job,
        )
    except (UnsupportedResumeType, ResumeTooLarge) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except AIProviderUnavailable as exc:
        raise HTTPException(
            status_code=(
                status.HTTP_503_SERVICE_UNAVAILABLE
                if exc.retryable
                else status.HTTP_502_BAD_GATEWAY
            ),
            detail=str(exc),
        ) from exc

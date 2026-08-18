from typing import Annotated, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status

from app.auth.dependencies import CurrentUser, DbSession, OptionalUser
from app.schemas.job_search import (
    DatePosted,
    EmploymentType,
    ExperienceLevel,
    JobDetailResponse,
    JobSearchQuery,
    JobSearchResponse,
    JobSummary,
)
from app.services.jobs import service
from app.services.jobs.provider import ProviderNotConfigured

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


def search_query(
    q: str = Query("developer", max_length=200, description="Title, skill or keyword"),
    location: Optional[str] = Query(None, max_length=120),
    country: Optional[str] = Query(None, max_length=8),
    employment_type: Optional[EmploymentType] = None,
    experience: Optional[ExperienceLevel] = None,
    date_posted: Optional[DatePosted] = None,
    remote_only: bool = False,
    salary_min: Optional[float] = Query(None, ge=0),
    page: int = Query(1, ge=1, le=50),
) -> JobSearchQuery:
    return JobSearchQuery(
        q=q, location=location, country=country, employment_type=employment_type,
        experience=experience, date_posted=date_posted, remote_only=remote_only,
        salary_min=salary_min, page=page,
    )


@router.get("/search", response_model=JobSearchResponse, summary="Search jobs")
async def search(
    session: DbSession,
    user: OptionalUser,
    query: Annotated[JobSearchQuery, Depends(search_query)],
) -> JobSearchResponse:
    """Browsable anonymously; `is_saved` is populated when signed in.

    The provider key stays server-side — the browser never sees it.
    """
    try:
        return await service.search_jobs(session, query, user)
    except ProviderNotConfigured as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc


@router.get("/saved", response_model=list[JobSummary], summary="List saved jobs")
async def saved(session: DbSession, user: CurrentUser) -> list[JobSummary]:
    return await service.list_saved_jobs(session, user)


@router.get("/{job_id}", response_model=JobDetailResponse, summary="Job detail")
async def detail(
    session: DbSession, user: OptionalUser, job_id: str = Path(..., max_length=255)
) -> JobDetailResponse:
    try:
        return await service.get_job(session, job_id, user)
    except service.JobNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Job not found."
        ) from exc


@router.put("/{job_id}/save", status_code=status.HTTP_204_NO_CONTENT)
async def save(session: DbSession, user: CurrentUser, job_id: str) -> None:
    try:
        await service.save_job(session, user, job_id)
    except service.JobNotFound as exc:
        raise HTTPException(status_code=404, detail="Job not found.") from exc


@router.delete("/{job_id}/save", status_code=status.HTTP_204_NO_CONTENT)
async def unsave(session: DbSession, user: CurrentUser, job_id: str) -> None:
    await service.unsave_job(session, user, job_id)


@router.post("/{job_id}/interactions", status_code=status.HTTP_204_NO_CONTENT)
async def interact(
    session: DbSession,
    user: CurrentUser,
    job_id: str,
    kind: Literal["view", "save", "apply_clicked", "practice_started"] = Query(...),
) -> None:
    """`apply_clicked` is the strongest intent signal we collect."""
    try:
        await service.record_interaction(session, user, job_id, kind)
    except service.JobNotFound as exc:
        raise HTTPException(status_code=404, detail="Job not found.") from exc

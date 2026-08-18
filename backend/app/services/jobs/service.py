import logging
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models import ExternalJob, JobInteraction, SavedJob, User
from app.schemas.job_search import (
    JobDetailResponse,
    JobSearchQuery,
    JobSearchResponse,
    JobSummary,
)
from app.services.cache import cache_get, cache_set
from app.services.jobs.normalization import normalize_job
from app.services.jobs.provider import ProviderUnavailable, get_provider, provider_for

logger = logging.getLogger(__name__)

PAGE_SIZE = 20


class JobNotFound(LookupError):
    pass


def _preview(description: str, limit: int = 240) -> str:
    text = " ".join((description or "").split())
    return text[:limit] + ("…" if len(text) > limit else "")


def _to_summary(job: ExternalJob, *, is_saved: bool = False) -> JobSummary:
    return JobSummary(
        id=job.id,
        external_job_id=job.external_job_id,
        provider=job.provider,
        title=job.title,
        company=job.company,
        company_logo_url=job.company_logo_url,
        location=job.location,
        is_remote=job.is_remote,
        employment_type=job.employment_type,
        experience_level=job.experience_level,
        salary_text=job.salary_text,
        skills=job.skills or [],
        description_preview=_preview(job.description),
        posted_at=job.posted_at,
        source_url=job.source_url,
        publisher=job.publisher,
        is_saved=is_saved,
    )


def _to_detail(job: ExternalJob, *, is_saved: bool = False) -> JobDetailResponse:
    return JobDetailResponse(
        **_to_summary(job, is_saved=is_saved).model_dump(),
        description=job.description,
        requirements=job.requirements or [],
        benefits=job.benefits or [],
        salary_min=job.salary_min,
        salary_max=job.salary_max,
        salary_currency=job.salary_currency,
        city=job.city,
        country=job.country,
    )


async def _upsert_job(session: AsyncSession, values: dict[str, Any]) -> Optional[ExternalJob]:
    """Idempotent upsert keyed on (provider, external_job_id)."""
    if not values.get("external_job_id"):
        return None

    existing = await session.scalar(
        select(ExternalJob).where(
            ExternalJob.provider == values["provider"],
            ExternalJob.external_job_id == values["external_job_id"],
        )
    )

    if existing is None:
        existing = ExternalJob(**values)
        session.add(existing)
    else:
        for key, value in values.items():
            setattr(existing, key, value)

    await session.flush()
    return existing


async def _saved_job_ids(session: AsyncSession, user: Optional[User], job_ids: list[str]) -> set[str]:
    if user is None or not job_ids:
        return set()
    rows = await session.scalars(
        select(SavedJob.job_id).where(
            SavedJob.user_id == user.id, SavedJob.job_id.in_(job_ids)
        )
    )
    return set(rows.all())


async def _fallback_from_store(
    session: AsyncSession, query: JobSearchQuery, user: Optional[User]
) -> JobSearchResponse:
    """Serve our own copies when the provider is down.

    Showing results from a while ago beats showing an error.
    """
    statement = select(ExternalJob)

    if query.q:
        pattern = f"%{query.q.lower()}%"
        statement = statement.where(ExternalJob.title.ilike(pattern))
    if query.remote_only:
        statement = statement.where(ExternalJob.is_remote.is_(True))
    if query.experience:
        statement = statement.where(ExternalJob.experience_level == query.experience)

    statement = (
        statement.order_by(ExternalJob.updated_at.desc())
        .offset((query.page - 1) * PAGE_SIZE)
        .limit(PAGE_SIZE + 1)
    )

    jobs = list(await session.scalars(statement))
    has_more = len(jobs) > PAGE_SIZE
    jobs = jobs[:PAGE_SIZE]

    saved = await _saved_job_ids(session, user, [j.id for j in jobs])

    return JobSearchResponse(
        items=[_to_summary(j, is_saved=j.id in saved) for j in jobs],
        page=query.page,
        has_more=has_more,
        stale_as_of=max((j.updated_at for j in jobs), default=None),
    )


async def search_jobs(
    session: AsyncSession, query: JobSearchQuery, user: Optional[User] = None
) -> JobSearchResponse:
    cache_key = query.cache_key()

    cached = await cache_get(cache_key)
    if cached is not None:
        job_ids = [item["id"] for item in cached["items"]]
        saved = await _saved_job_ids(session, user, job_ids)
        for item in cached["items"]:
            item["is_saved"] = item["id"] in saved
        return JobSearchResponse(**cached, cached=True)

    try:
        raw_jobs = await get_provider().search(query)
    except ProviderUnavailable as exc:
        logger.warning("Provider unavailable, falling back to stored jobs: %s", exc)
        return await _fallback_from_store(session, query, user)

    jobs: list[ExternalJob] = []
    for raw in raw_jobs:
        job = await _upsert_job(session, normalize_job(raw, provider_for(raw)))
        if job is not None:
            jobs.append(job)

    # Salary is not a provider filter; apply it after normalization.
    if query.salary_min is not None:
        jobs = [
            job for job in jobs
            if job.salary_max is None or job.salary_max >= query.salary_min
        ]

    saved = await _saved_job_ids(session, user, [job.id for job in jobs])

    # The sample catalogue is served whole on page 1, so a full page of samples
    # is the end of it — not a hint that page 2 exists.
    from app.services.jobs.sample_data import SAMPLE_PROVIDER

    all_samples = bool(jobs) and all(job.provider == SAMPLE_PROVIDER for job in jobs)

    response = JobSearchResponse(
        items=[_to_summary(job, is_saved=job.id in saved) for job in jobs],
        page=query.page,
        has_more=not all_samples and len(raw_jobs) >= PAGE_SIZE,
    )

    payload = response.model_dump(mode="json")
    payload.pop("cached", None)
    await cache_set(cache_key, payload, settings.job_search_cache_seconds)

    return response


async def get_job(
    session: AsyncSession, job_id: str, user: Optional[User] = None
) -> JobDetailResponse:
    job = await session.get(ExternalJob, job_id)

    if job is None:
        job = await session.scalar(
            select(ExternalJob).where(ExternalJob.external_job_id == job_id)
        )

    if job is None:
        try:
            raw = await get_provider().fetch(job_id)
        except ProviderUnavailable as exc:
            raise JobNotFound(str(job_id)) from exc
        if raw is None:
            raise JobNotFound(str(job_id))
        job = await _upsert_job(session, normalize_job(raw, provider_for(raw)))
        if job is None:
            raise JobNotFound(str(job_id))

    saved = await _saved_job_ids(session, user, [job.id])
    return _to_detail(job, is_saved=job.id in saved)


async def save_job(session: AsyncSession, user: User, job_id: str) -> None:
    job = await session.get(ExternalJob, job_id)
    if job is None:
        raise JobNotFound(job_id)

    existing = await session.scalar(
        select(SavedJob).where(SavedJob.user_id == user.id, SavedJob.job_id == job.id)
    )
    if existing is None:
        session.add(SavedJob(user_id=user.id, job_id=job.id))
        await session.flush()


async def unsave_job(session: AsyncSession, user: User, job_id: str) -> None:
    existing = await session.scalar(
        select(SavedJob).where(SavedJob.user_id == user.id, SavedJob.job_id == job_id)
    )
    if existing is not None:
        await session.delete(existing)
        await session.flush()


async def list_saved_jobs(session: AsyncSession, user: User) -> list[JobSummary]:
    """Scoped to the caller in SQL — never fetched globally and filtered client-side."""
    jobs = await session.scalars(
        select(ExternalJob)
        .join(SavedJob, SavedJob.job_id == ExternalJob.id)
        .where(SavedJob.user_id == user.id)
        .order_by(SavedJob.created_at.desc())
    )
    return [_to_summary(job, is_saved=True) for job in jobs]


async def record_interaction(
    session: AsyncSession, user: User, job_id: str, kind: str
) -> None:
    job = await session.get(ExternalJob, job_id)
    if job is None:
        raise JobNotFound(job_id)
    session.add(JobInteraction(user_id=user.id, job_id=job.id, kind=kind))
    await session.flush()

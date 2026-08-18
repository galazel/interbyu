import logging
import tempfile
from pathlib import Path
from typing import Optional
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models import (
    ApplicationSimulation,
    ExternalJob,
    Resume,
    ResumeAnalysis,
    User,
)
from app.graphs.resume.workflow import graph as resume_graph
from app.helpers.ai_errors import AIProviderUnavailable, as_provider_error
from app.schemas.applicant_details import ApplicantDetail
from app.schemas.screening_response import ScreeningResponse

logger = logging.getLogger(__name__)

ALLOWED_SUFFIXES = {".pdf", ".docx", ".doc"}


class ResumeTooLarge(ValueError):
    pass


class UnsupportedResumeType(ValueError):
    pass


async def _spool_to_disk(upload: UploadFile) -> tuple[str, str]:
    """Write the upload to a temp file and return (path, original filename)."""
    filename = upload.filename or "resume.pdf"
    suffix = Path(filename).suffix.lower()

    if suffix not in ALLOWED_SUFFIXES:
        raise UnsupportedResumeType(
            f"Unsupported file type '{suffix or filename}'. Upload a PDF or DOCX."
        )

    content = await upload.read()

    if not content:
        raise UnsupportedResumeType("The uploaded file is empty.")

    if len(content) > settings.max_resume_bytes:
        raise ResumeTooLarge(
            f"Resume exceeds the {settings.max_resume_bytes // (1024 * 1024)}MB limit."
        )

    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp:
        temp.write(content)
        return temp.name, filename


async def screen_resume(
    upload: UploadFile,
    applicant: ApplicantDetail,
    user_id: str,
    session: Optional[AsyncSession] = None,
    user: Optional[User] = None,
    job: Optional[ExternalJob] = None,
) -> ScreeningResponse:
    """Run a resume through the screening graph.

    This function owns the temp file's lifecycle. The graph node only reads it,
    and the file is removed even when the graph raises.

    Persistence is optional. With a `session`, `user` and `job`, the resume and
    its analysis are stored against a preparation journey, which is what the
    interview later hangs off. Without them the screening is a stateless
    one-shot — still useful, just not remembered.
    """
    size_bytes = 0
    path, filename = await _spool_to_disk(upload)
    resume_id = str(uuid4())

    try:
        size_bytes = Path(path).stat().st_size
    except OSError:
        pass

    try:
        result = await resume_graph.ainvoke({
            "applicant": applicant,
            "resume_path": path,
            "resume_filename": filename,
            "user_id": user_id,
            "resume_id": resume_id,
        })
    except Exception as exc:
        provider_error = as_provider_error(exc)
        if provider_error is not None:
            raise provider_error from exc
        raise
    finally:
        try:
            Path(path).unlink(missing_ok=True)
        except OSError:
            logger.warning("Could not remove temp resume %s", path, exc_info=True)

    response = ScreeningResponse(
        resume_id=resume_id,
        qualified=bool(result.get("is_qualified")),
        analysis=result["analysis"],
        coaching=result.get("coaching"),
        indexed=bool(result.get("indexed")),
    )

    if session is not None and user is not None and job is not None:
        simulation_id = await _persist_screening(
            session,
            user=user,
            job=job,
            resume_id=resume_id,
            filename=filename,
            content_type=upload.content_type or "application/octet-stream",
            size_bytes=size_bytes,
            extracted_text=_extracted_text(result),
            response=response,
        )
        response = response.model_copy(update={"simulation_id": simulation_id})

    return response


def _extracted_text(result: dict) -> str:
    """The resume as plain text, for later question generation.

    Stored on the row so an interview never has to re-parse the original file,
    which may no longer exist — uploads are spooled to a temp path and deleted.
    """
    documents = result.get("documents") or []
    return "\n\n".join(
        getattr(document, "page_content", "") for document in documents
    ).strip()


async def _persist_screening(
    session: AsyncSession,
    *,
    user: User,
    job: ExternalJob,
    resume_id: str,
    filename: str,
    content_type: str,
    size_bytes: int,
    extracted_text: str,
    response: ScreeningResponse,
) -> str:
    """Store the resume, its analysis, and the journey they belong to."""
    previous = int(
        await session.scalar(
            select(func.count())
            .select_from(Resume)
            .where(Resume.user_id == user.id)
        )
        or 0
    )

    resume_row = Resume(
        id=resume_id,
        user_id=user.id,
        # Versioned, never overwritten: the before/after is the product.
        version=previous + 1,
        filename=filename,
        content_type=content_type,
        size_bytes=size_bytes,
        extracted_text=extracted_text or None,
        is_indexed=response.indexed,
    )
    session.add(resume_row)
    await session.flush()

    simulation = await session.scalar(
        select(ApplicationSimulation).where(
            ApplicationSimulation.user_id == user.id,
            ApplicationSimulation.job_id == job.id,
        )
    )

    if simulation is None:
        simulation = ApplicationSimulation(
            user_id=user.id,
            job_id=job.id,
            resume_id=resume_row.id,
            status="screened",
            full_name=user.full_name,
            email=user.email,
        )
        session.add(simulation)
        await session.flush()
    else:
        # Re-screening with a newer resume replaces the one on file.
        simulation.resume_id = resume_row.id
        simulation.status = "screened"

    session.add(
        ResumeAnalysis(
            simulation_id=simulation.id,
            resume_id=resume_row.id,
            job_id=job.id,
            qualified=response.qualified,
            match_score=float(response.analysis.overall_match_score),
            analysis=response.analysis.model_dump(),
            coaching=response.coaching.model_dump() if response.coaching else None,
        )
    )
    await session.flush()

    return simulation.id

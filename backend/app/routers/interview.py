import asyncio
from typing import Optional

from fastapi import APIRouter, File, HTTPException, Path, Query, UploadFile, status

from app.auth.dependencies import CurrentUser, DbSession
from app.helpers.speech import (
    TranscriptionUnavailable,
    UnsupportedAudioType,
    transcribe_bytes,
)
from app.schemas.interview import (
    InterviewResult,
    InterviewSessionSummary,
    InterviewTurnResponse,
    StartInterviewRequest,
    SubmitAnswerRequest,
)
from app.helpers.ai_errors import AIProviderUnavailable, as_provider_error
from app.services import interview as service

router = APIRouter(prefix="/api/interviews", tags=["interviews"])


def _not_found(exc: Exception) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND, detail="Interview not found."
    )


def _provider_http_error(exc: AIProviderUnavailable) -> HTTPException:
    return HTTPException(
        status_code=(
            status.HTTP_503_SERVICE_UNAVAILABLE
            if exc.retryable
            else status.HTTP_502_BAD_GATEWAY
        ),
        detail=str(exc),
    )


@router.post(
    "",
    response_model=InterviewTurnResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Start an interview attempt",
)
async def start(
    session: DbSession,
    user: CurrentUser,
    payload: StartInterviewRequest,
) -> InterviewTurnResponse:
    """Generate the questions and rubric, then return the first question.

    Retrying is just calling this again for the same job: each call is a new
    attempt on the same preparation journey, numbered in order.
    """
    try:
        return await service.start_interview(
            session,
            user,
            job_id=payload.job_id,
            resume_id=payload.resume_id,
            difficulty=payload.difficulty,
        )
    except service.JobNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Job not found."
        ) from exc
    except service.NotQualified as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "Your resume did not pass screening for this role, so the "
                "interview is not available."
            ),
        ) from exc
    except Exception as exc:
        provider_error = as_provider_error(exc)
        if provider_error is not None:
            raise _provider_http_error(provider_error) from exc
        raise


@router.get(
    "",
    response_model=list[InterviewSessionSummary],
    summary="List your interview attempts",
)
async def history(
    session: DbSession,
    user: CurrentUser,
    job_id: Optional[str] = Query(None, max_length=64),
) -> list[InterviewSessionSummary]:
    return await service.list_sessions(session, user, job_id=job_id)


@router.get(
    "/{session_id}",
    response_model=InterviewTurnResponse,
    summary="Resume an interview",
)
async def current(
    session: DbSession,
    user: CurrentUser,
    session_id: str = Path(..., max_length=36),
) -> InterviewTurnResponse:
    """Where the interview stands. Safe to call on a reload or a new device."""
    try:
        return await service.get_current_turn(session, user, session_id)
    except service.InterviewNotFound as exc:
        raise _not_found(exc) from exc


@router.post(
    "/{session_id}/answers",
    response_model=InterviewTurnResponse,
    summary="Answer the current question",
)
async def answer(
    session: DbSession,
    user: CurrentUser,
    payload: SubmitAnswerRequest,
    session_id: str = Path(..., max_length=36),
) -> InterviewTurnResponse:
    """Score this answer and return the next question with the feedback."""
    try:
        return await service.submit_answer(
            session, user, session_id=session_id, answer=payload.answer
        )
    except service.InterviewNotFound as exc:
        raise _not_found(exc) from exc
    except service.InterviewAlreadyFinished as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This interview has already finished.",
        ) from exc
    except service.NoQuestionsRemaining as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Every question has been answered. Finish the interview to see your result.",
        ) from exc
    except Exception as exc:
        provider_error = as_provider_error(exc)
        if provider_error is not None:
            raise _provider_http_error(provider_error) from exc
        raise


@router.post(
    "/{session_id}/answers/audio",
    response_model=InterviewTurnResponse,
    summary="Answer the current question by voice",
)
async def answer_by_voice(
    session: DbSession,
    user: CurrentUser,
    session_id: str = Path(..., max_length=36),
    audio: UploadFile = File(..., description="A recording of the spoken answer"),
) -> InterviewTurnResponse:
    """Transcribe a recording, then score it exactly as a typed answer.

    The transcript is echoed back so the candidate can see what was heard.
    Audio itself is never stored: it adds a storage and privacy burden, and
    nothing downstream reads it.
    """
    content = await audio.read()

    try:
        transcript = await asyncio.to_thread(
            transcribe_bytes, content, audio.filename or "answer.webm"
        )
    except UnsupportedAudioType as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc
    except TranscriptionUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc

    if not transcript:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No speech was detected in the recording.",
        )

    try:
        result = await service.submit_answer(
            session, user, session_id=session_id, answer=transcript
        )
    except service.InterviewNotFound as exc:
        raise _not_found(exc) from exc
    except service.InterviewAlreadyFinished as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This interview has already finished.",
        ) from exc
    except service.NoQuestionsRemaining as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Every question has been answered.",
        ) from exc

    return result.model_copy(update={"transcript_of_answer": transcript})


@router.post(
    "/{session_id}/finish",
    response_model=InterviewResult,
    summary="Finish and score the interview",
)
async def finish(
    session: DbSession,
    user: CurrentUser,
    session_id: str = Path(..., max_length=36),
) -> InterviewResult:
    """Close the attempt and compute the final result.

    Callable early: a candidate who stops halfway is scored on what they
    answered, not penalised for the questions they never saw.
    """
    try:
        return await service.finish_interview(session, user, session_id)
    except service.InterviewNotFound as exc:
        raise _not_found(exc) from exc


@router.get(
    "/{session_id}/result",
    response_model=InterviewResult,
    summary="Read a finished interview's result",
)
async def result(
    session: DbSession,
    user: CurrentUser,
    session_id: str = Path(..., max_length=36),
) -> InterviewResult:
    try:
        return await service.get_result(session, user, session_id)
    except service.InterviewNotFound as exc:
        raise _not_found(exc) from exc

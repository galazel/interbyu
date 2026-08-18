"""Interview session lifecycle.

The interview is turn-based and its state is the database, not a graph
checkpointer: a candidate can answer two questions, close the tab, and come
back tomorrow to finish. Every read below is scoped through the owning
simulation's `user_id`, so one candidate can never load another's transcript.

Scores are computed here, never taken from the model. The evaluator awards
points per criterion; this module does the weighting, the averaging and the
bucketing into headline scores. Keeping the arithmetic out of the prompt is
what makes two attempts at the same job comparable.
"""

import logging
from datetime import datetime, timezone
from typing import Optional

from langchain_core.messages import HumanMessage
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models import (
    ApplicationSimulation,
    ExternalJob,
    InterviewEvaluation,
    InterviewMessage,
    InterviewSession,
    Resume,
    ResumeAnalysis,
    User,
)
from app.graphs.interview.evaluate_answer import evaluate_answer
from app.graphs.interview.workflow import graph as prep_graph
from app.schemas.criteria import EvaluationCriterion
from app.schemas.evaluation_response import EvaluationResponse
from app.schemas.interview import (
    InterviewQuestion,
    InterviewResult,
    InterviewSessionSummary,
    InterviewTurnResponse,
    LearningResource,
    TurnFeedback,
)
from app.schemas.question_response import GeneratedQuestion
from app.services.jobs.normalization import to_job_detail

logger = logging.getLogger(__name__)


class InterviewNotFound(LookupError):
    pass


class JobNotFound(LookupError):
    pass


class InterviewAlreadyFinished(RuntimeError):
    pass


class NoQuestionsRemaining(RuntimeError):
    pass


class NotQualified(RuntimeError):
    """The screening said no, so the interview never opens."""

    def __init__(self, job_id: str, match_score: Optional[float] = None) -> None:
        super().__init__(job_id)
        self.job_id = job_id
        self.match_score = match_score


# Headline scores are a view over the rubric, which is generated per job and so
# never uses a fixed set of criterion names. Each criterion is bucketed by what
# its name suggests it measures; anything unrecognised contributes to the
# overall score only.
SCORE_BUCKETS = {
    "technical": ("technical", "knowledge", "code", "coding", "system design",
                  "architecture", "engineering", "domain"),
    "communication": ("communication", "clarity", "articulat", "presentation",
                      "collaborat", "teamwork", "stakeholder"),
    "confidence": ("confidence", "ownership", "professional", "poise",
                   "leadership", "initiative"),
    "problem_solving": ("problem", "analytic", "critical thinking", "reasoning",
                        "debug", "troubleshoot", "adaptab"),
}


def _difficulty_for(job: ExternalJob) -> str:
    return {
        "internship": "easy",
        "entry": "easy",
        "associate": "standard",
        "mid": "standard",
        "senior": "hard",
    }.get(job.experience_level or "", "standard")


async def _load_job(session: AsyncSession, job_id: str) -> ExternalJob:
    """Accept either our id or the provider's, the way the jobs API does."""
    job = await session.scalar(select(ExternalJob).where(ExternalJob.id == job_id))
    if job is None:
        job = await session.scalar(
            select(ExternalJob).where(ExternalJob.external_job_id == job_id)
        )
    if job is None:
        raise JobNotFound(job_id)
    return job


async def _latest_resume(
    session: AsyncSession, user: User, resume_id: Optional[str]
) -> Optional[Resume]:
    query = select(Resume).where(Resume.user_id == user.id)

    if resume_id:
        # Scoped by user: a resume id from another account must not resolve.
        query = query.where(Resume.id == resume_id)
    else:
        query = query.order_by(Resume.version.desc(), Resume.created_at.desc())

    return await session.scalar(query.limit(1))


async def _latest_screening(
    session: AsyncSession, user: User, job: ExternalJob, resume: Optional[Resume]
) -> Optional[ResumeAnalysis]:
    """The most recent screening this user ran against this job."""
    query = (
        select(ResumeAnalysis)
        .join(Resume, Resume.id == ResumeAnalysis.resume_id)
        .where(Resume.user_id == user.id, ResumeAnalysis.job_id == job.id)
        .order_by(ResumeAnalysis.created_at.desc())
    )
    if resume is not None:
        scoped = await session.scalar(
            query.where(ResumeAnalysis.resume_id == resume.id).limit(1)
        )
        if scoped is not None:
            return scoped
    return await session.scalar(query.limit(1))


async def _get_or_create_simulation(
    session: AsyncSession, user: User, job: ExternalJob, resume: Optional[Resume]
) -> ApplicationSimulation:
    """One user plus one job is one preparation journey, however many attempts."""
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
            resume_id=resume.id if resume else None,
            status="started",
            full_name=user.full_name,
            email=user.email,
        )
        session.add(simulation)
        await session.flush()
    elif resume is not None and simulation.resume_id != resume.id:
        # A newer resume means a different candidate on paper.
        simulation.resume_id = resume.id

    return simulation


async def _owned_session(
    session: AsyncSession, user: User, session_id: str
) -> InterviewSession:
    """Load an interview, or raise as if it does not exist.

    Ownership failures are deliberately indistinguishable from a missing row —
    a 403 here would confirm that someone else's session id is real.
    """
    interview = await session.scalar(
        select(InterviewSession)
        .join(
            ApplicationSimulation,
            ApplicationSimulation.id == InterviewSession.simulation_id,
        )
        .where(
            InterviewSession.id == session_id,
            ApplicationSimulation.user_id == user.id,
        )
    )

    if interview is None:
        raise InterviewNotFound(session_id)

    return interview


async def _messages(
    session: AsyncSession, interview_id: str
) -> list[InterviewMessage]:
    result = await session.scalars(
        select(InterviewMessage)
        .where(InterviewMessage.session_id == interview_id)
        .order_by(InterviewMessage.turn_index)
    )
    return list(result)


def _questions_of(interview: InterviewSession) -> list[InterviewQuestion]:
    return [
        InterviewQuestion(
            index=index,
            question=item.get("question", ""),
            kind=item.get("kind", "general"),
        )
        for index, item in enumerate(interview.questions or [])
    ]


def _criteria_of(interview: InterviewSession) -> list[EvaluationCriterion]:
    return [EvaluationCriterion(**item) for item in (interview.criteria or [])]


async def _answered_count(session: AsyncSession, interview_id: str) -> int:
    return int(
        await session.scalar(
            select(func.count())
            .select_from(InterviewMessage)
            .where(
                InterviewMessage.session_id == interview_id,
                InterviewMessage.role == "applicant",
            )
        )
        or 0
    )


async def start_interview(
    session: AsyncSession,
    user: User,
    *,
    job_id: str,
    resume_id: Optional[str] = None,
    difficulty: Optional[str] = None,
) -> InterviewTurnResponse:
    """Prepare a fresh attempt and hand back the first question."""
    job = await _load_job(session, job_id)
    resume = await _latest_resume(session, user, resume_id)

    # The screening is the gate, not a suggestion: an unqualified candidate
    # cannot spend an attempt on a role the rubric would score them out of.
    screening = await _latest_screening(session, user, job, resume)
    if screening is None or not screening.qualified:
        raise NotQualified(
            job.id, screening.match_score if screening is not None else None
        )

    simulation = await _get_or_create_simulation(session, user, job, resume)

    previous = int(
        await session.scalar(
            select(func.count())
            .select_from(InterviewSession)
            .where(InterviewSession.simulation_id == simulation.id)
        )
        or 0
    )

    resolved_difficulty = difficulty or _difficulty_for(job)

    prepared = await prep_graph.ainvoke({
        "job": to_job_detail(job),
        "resume_excerpt": _resume_excerpt(resume),
        "difficulty": resolved_difficulty,
        "question_count": settings.interview_question_count,
    })

    questions: list[GeneratedQuestion] = prepared["questions"]
    criteria: list[EvaluationCriterion] = prepared["criteria"]

    interview = InterviewSession(
        simulation_id=simulation.id,
        attempt_number=previous + 1,
        status="in_progress",
        difficulty=resolved_difficulty,
        questions=[question.model_dump() for question in questions],
        criteria=[criterion.model_dump() for criterion in criteria],
        started_at=datetime.now(timezone.utc),
        credit_consumed=True,
    )
    session.add(interview)
    await session.flush()

    simulation.status = "interviewing"

    first = _questions_of(interview)[0] if questions else None
    if first is not None:
        await _record_question(session, interview, first)

    return InterviewTurnResponse(
        session_id=interview.id,
        status="in_progress",
        question=first,
        question_audio_text=first.question if first else None,
        answered_count=0,
        total_questions=len(questions),
    )


def _resume_excerpt(resume: Optional[Resume], limit: int = 6000) -> str:
    if resume is None or not resume.extracted_text:
        return (
            "No resume on file. Ask about the candidate's background directly "
            "rather than referring to specific past work."
        )
    text = resume.extracted_text.strip()
    return text[:limit]


# `uq_message_turn` makes turn_index unique per session, so a question and the
# answer to it cannot share one. Each message is its own turn: question N sits
# at 2N and its answer at 2N+1, which keeps the transcript in insertion order
# and makes both positions derivable from the question index alone.
def _question_turn(question_index: int) -> int:
    return question_index * 2


def _answer_turn(question_index: int) -> int:
    return question_index * 2 + 1


async def _record_question(
    session: AsyncSession, interview: InterviewSession, question: InterviewQuestion
) -> None:
    """Append the interviewer's turn, unless it is already there.

    Re-entrant on purpose: fetching the current question is a GET the client may
    repeat, and a duplicate turn_index would violate uq_message_turn.
    """
    turn_index = _question_turn(question.index)

    existing = await session.scalar(
        select(InterviewMessage).where(
            InterviewMessage.session_id == interview.id,
            InterviewMessage.turn_index == turn_index,
        )
    )
    if existing is not None:
        return

    session.add(
        InterviewMessage(
            session_id=interview.id,
            turn_index=turn_index,
            role="interviewer",
            content=question.question,
        )
    )
    await session.flush()


async def submit_answer(
    session: AsyncSession,
    user: User,
    *,
    session_id: str,
    answer: str,
) -> InterviewTurnResponse:
    """Score the current answer and advance to the next question."""
    interview = await _owned_session(session, user, session_id)

    if interview.status in ("completed", "abandoned"):
        raise InterviewAlreadyFinished(session_id)

    questions = _questions_of(interview)
    criteria = _criteria_of(interview)
    answered = await _answered_count(session, interview.id)

    if answered >= len(questions):
        raise NoQuestionsRemaining(session_id)

    current = questions[answered]
    job = await _job_for_session(session, interview)

    evaluation = evaluate_answer(
        job=to_job_detail(job),
        question=current.question,
        answer=answer,
        criteria=criteria,
    )

    session.add(
        InterviewMessage(
            session_id=interview.id,
            turn_index=_answer_turn(current.index),
            role="applicant",
            content=answer.strip(),
        )
    )
    await session.flush()

    turns_done = answered + 1
    next_question = questions[turns_done] if turns_done < len(questions) else None

    if next_question is not None:
        await _record_question(session, interview, next_question)
        status = "in_progress"
    else:
        # The last answer ends the interview. Scoring happens on the finish
        # call so the client can show the final turn's feedback first.
        status = "in_progress"

    _store_turn_evaluation(interview, current.index, evaluation)

    return InterviewTurnResponse(
        session_id=interview.id,
        status=status,
        question=next_question,
        question_audio_text=next_question.question if next_question else None,
        feedback=TurnFeedback(turn_index=current.index, evaluation=evaluation),
        answered_count=turns_done,
        total_questions=len(questions),
    )


def _store_turn_evaluation(
    interview: InterviewSession, turn_index: int, evaluation: EvaluationResponse
) -> None:
    """Keep per-turn scoring on the session row.

    It lives alongside the questions rather than in its own table because it is
    always read as a whole with the session, and never queried across sessions.
    """
    turns = dict(interview.questions[turn_index]) if interview.questions else {}
    turns["evaluation"] = evaluation.model_dump()

    updated = list(interview.questions or [])
    updated[turn_index] = turns
    # Reassigned rather than mutated: SQLAlchemy does not track in-place
    # changes to a JSON column, and the scores would silently never persist.
    interview.questions = updated


async def _job_for_session(
    session: AsyncSession, interview: InterviewSession
) -> ExternalJob:
    job = await session.scalar(
        select(ExternalJob)
        .join(
            ApplicationSimulation,
            ApplicationSimulation.job_id == ExternalJob.id,
        )
        .where(ApplicationSimulation.id == interview.simulation_id)
    )
    if job is None:
        raise JobNotFound(interview.simulation_id)
    return job


async def get_current_turn(
    session: AsyncSession, user: User, session_id: str
) -> InterviewTurnResponse:
    """Resume an interview: what is being asked, and how far along we are."""
    interview = await _owned_session(session, user, session_id)
    questions = _questions_of(interview)
    answered = await _answered_count(session, interview.id)

    current = questions[answered] if answered < len(questions) else None
    if current is not None:
        await _record_question(session, interview, current)

    return InterviewTurnResponse(
        session_id=interview.id,
        status=interview.status,
        question=current,
        question_audio_text=current.question if current else None,
        answered_count=answered,
        total_questions=len(questions),
    )


def _stored_evaluations(interview: InterviewSession) -> list[tuple[int, EvaluationResponse]]:
    stored = []
    for index, item in enumerate(interview.questions or []):
        payload = item.get("evaluation")
        if payload:
            stored.append((index, EvaluationResponse(**payload)))
    return stored


def _bucket_for(criterion_name: str) -> Optional[str]:
    lowered = criterion_name.casefold()
    for bucket, hints in SCORE_BUCKETS.items():
        if any(hint in lowered for hint in hints):
            return bucket
    return None


def _aggregate(
    evaluations: list[EvaluationResponse],
) -> tuple[float, dict[str, Optional[float]], list[dict]]:
    """Roll per-turn rubric scores into the headline numbers.

    Turns the evaluator could not score are excluded rather than counted as
    zero — an upstream outage is not the candidate's fault.
    """
    scored = [evaluation for evaluation in evaluations if evaluation.scored]

    if not scored:
        return 0.0, {bucket: None for bucket in SCORE_BUCKETS}, []

    overall = round(
        sum(evaluation.total_score for evaluation in scored) / len(scored), 2
    )

    # points[name] = (awarded, available) summed across every scored turn.
    points: dict[str, list[float]] = {}
    for evaluation in scored:
        for score in evaluation.criterion_scores:
            entry = points.setdefault(score.criterion, [0.0, 0.0])
            entry[0] += score.score
            entry[1] += score.weight

    criterion_scores = [
        {
            "criterion": name,
            "awarded": round(awarded, 2),
            "available": round(available, 2),
            "percent": round(awarded / available * 100, 1) if available else 0.0,
        }
        for name, (awarded, available) in points.items()
    ]
    criterion_scores.sort(key=lambda row: row["percent"])

    buckets: dict[str, Optional[float]] = {}
    for bucket in SCORE_BUCKETS:
        awarded = sum(
            points[name][0] for name in points if _bucket_for(name) == bucket
        )
        available = sum(
            points[name][1] for name in points if _bucket_for(name) == bucket
        )
        # None, not zero: the rubric for this job simply had nothing measuring
        # this. Showing 0% would read as a failure the candidate never had.
        buckets[bucket] = round(awarded / available * 100, 1) if available else None

    return overall, buckets, criterion_scores


def _summarize(
    job: ExternalJob,
    evaluations: list[EvaluationResponse],
    overall: float,
    weakest: list[dict],
):
    from app.agents.interview_summarizer import interview_summary_agent
    from app.schemas.interview import InterviewSummary

    transcript = "\n\n".join(
        f"Q{index + 1}: {evaluation.question}\n"
        f"Answer: {evaluation.applicant_answer}\n"
        f"Score: {evaluation.total_score}/100 — {evaluation.overall_feedback}"
        for index, evaluation in enumerate(evaluations)
    )

    weakest_list = "\n".join(
        f"- {row['criterion']}: {row['percent']}%" for row in weakest[:3]
    ) or "- Not enough data"

    prompt = f"""
    Debrief this practice interview.

    Role: {job.title} at {job.company}
    Overall score (already calculated, do not change it): {overall}/100

    Weakest criteria:
    {weakest_list}

    ==================================================
    TRANSCRIPT AND PER-QUESTION SCORING
    ==================================================

    {transcript}

    ==================================================
    OBJECTIVE
    ==================================================

    Write the narrative debrief. Ground every point in the answers above, and
    order the recommendation by what would move the score most.
    """

    try:
        result = interview_summary_agent.invoke({
            "messages": [HumanMessage(content=prompt)]
        })
        return result["structured_response"]
    except Exception:
        # The scores are already computed and persisted. A summariser failure
        # must not cost the candidate their result.
        logger.exception("Interview summariser failed; deriving summary from turns")
        return InterviewSummary(
            strengths=_dedupe(
                strength
                for evaluation in evaluations
                for strength in evaluation.strengths
            )[:5],
            weaknesses=_dedupe(
                weakness
                for evaluation in evaluations
                for weakness in evaluation.weaknesses
            )[:5],
            recommendation=(
                "Focus on "
                + ", ".join(row["criterion"] for row in weakest[:2])
                + ". Those cost you the most marks in this attempt."
            )
            if weakest
            else "Review the per-question feedback below.",
            learning_path=[
                LearningResource(
                    step=index + 1,
                    goal=f"Raise your {row['criterion']} answers to a pass.",
                    why=f"Scored {row['percent']}% across this interview.",
                    estimated_weeks=2,
                )
                for index, row in enumerate(weakest[:3])
            ],
        )


def _dedupe(items) -> list[str]:
    seen: dict[str, None] = {}
    for item in items:
        key = item.strip()
        if key:
            seen.setdefault(key, None)
    return list(seen)


async def finish_interview(
    session: AsyncSession, user: User, session_id: str
) -> InterviewResult:
    """Score the attempt and close it. Idempotent — re-finishing re-reads."""
    interview = await _owned_session(session, user, session_id)

    if interview.status == "completed":
        return await _build_result(session, interview)

    stored = _stored_evaluations(interview)
    evaluations = [evaluation for _index, evaluation in stored]
    scored = [evaluation for evaluation in evaluations if evaluation.scored]

    overall, buckets, criterion_scores = _aggregate(evaluations)

    if len(scored) < settings.interview_min_answers_to_score:
        # Nothing was answered. Close it out without a score rather than
        # recording a zero the candidate never earned.
        interview.status = "abandoned"
        interview.ended_at = datetime.now(timezone.utc)
        # The attempt was never really taken, so give the credit back.
        interview.credit_consumed = False
        await session.flush()
        return await _build_result(session, interview)

    job = await _job_for_session(session, interview)
    summary = _summarize(job, scored, overall, criterion_scores)

    evaluation_row = await session.scalar(
        select(InterviewEvaluation).where(
            InterviewEvaluation.session_id == interview.id
        )
    )
    if evaluation_row is None:
        evaluation_row = InterviewEvaluation(session_id=interview.id)
        session.add(evaluation_row)

    evaluation_row.overall_score = overall
    evaluation_row.technical_score = buckets["technical"]
    evaluation_row.communication_score = buckets["communication"]
    evaluation_row.confidence_score = buckets["confidence"]
    evaluation_row.problem_solving_score = buckets["problem_solving"]
    evaluation_row.strengths = summary.strengths
    evaluation_row.weaknesses = summary.weaknesses
    evaluation_row.recommendation = summary.recommendation
    evaluation_row.learning_path = [
        step.model_dump() for step in summary.learning_path
    ]
    evaluation_row.criterion_scores = criterion_scores

    interview.status = "completed"
    interview.ended_at = datetime.now(timezone.utc)

    simulation = await session.get(ApplicationSimulation, interview.simulation_id)
    if simulation is not None:
        simulation.status = "interviewed"

    await session.flush()
    return await _build_result(session, interview)


async def _build_result(
    session: AsyncSession, interview: InterviewSession
) -> InterviewResult:
    stored = _stored_evaluations(interview)
    row = await session.scalar(
        select(InterviewEvaluation).where(
            InterviewEvaluation.session_id == interview.id
        )
    )

    return InterviewResult(
        session_id=interview.id,
        attempt_number=interview.attempt_number,
        status=interview.status,
        overall_score=row.overall_score if row else 0.0,
        technical_score=row.technical_score if row else None,
        communication_score=row.communication_score if row else None,
        confidence_score=row.confidence_score if row else None,
        problem_solving_score=row.problem_solving_score if row else None,
        strengths=list(row.strengths) if row else [],
        weaknesses=list(row.weaknesses) if row else [],
        recommendation=row.recommendation if row else None,
        learning_path=[
            LearningResource(**step) for step in (row.learning_path if row else [])
        ],
        criterion_scores=list(row.criterion_scores) if row else [],
        turns=[
            TurnFeedback(turn_index=index, evaluation=evaluation)
            for index, evaluation in stored
        ],
        answered_count=len(stored),
        total_questions=len(interview.questions or []),
        started_at=interview.started_at,
        ended_at=interview.ended_at,
    )


async def get_result(
    session: AsyncSession, user: User, session_id: str
) -> InterviewResult:
    interview = await _owned_session(session, user, session_id)
    return await _build_result(session, interview)


async def list_sessions(
    session: AsyncSession, user: User, *, job_id: Optional[str] = None
) -> list[InterviewSessionSummary]:
    """Attempt history, newest first. Scoped to the caller."""
    query = (
        select(InterviewSession, ExternalJob, InterviewEvaluation)
        .join(
            ApplicationSimulation,
            ApplicationSimulation.id == InterviewSession.simulation_id,
        )
        .join(ExternalJob, ExternalJob.id == ApplicationSimulation.job_id)
        .outerjoin(
            InterviewEvaluation,
            InterviewEvaluation.session_id == InterviewSession.id,
        )
        .where(ApplicationSimulation.user_id == user.id)
        # attempt_number breaks the tie: two attempts started in the same second
        # share a created_at, and history that reorders itself between reloads
        # is worse than useless when the point is comparing attempt to attempt.
        .order_by(
            InterviewSession.created_at.desc(),
            InterviewSession.attempt_number.desc(),
        )
    )

    if job_id:
        query = query.where(ExternalJob.id == job_id)

    rows = (await session.execute(query)).all()

    return [
        InterviewSessionSummary(
            session_id=interview.id,
            job_id=job.id,
            job_title=job.title,
            company=job.company,
            attempt_number=interview.attempt_number,
            status=interview.status,
            overall_score=evaluation.overall_score if evaluation else None,
            answered_count=len(_stored_evaluations(interview)),
            total_questions=len(interview.questions or []),
            created_at=interview.created_at,
            ended_at=interview.ended_at,
        )
        for interview, job, evaluation in rows
    ]

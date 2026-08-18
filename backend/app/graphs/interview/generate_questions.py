import logging

from langchain_core.messages import HumanMessage

from app.agents.question_generator import question_generation_agent
from app.graphs.interview.interview_state import InterviewPrepState
from app.schemas.question_response import GeneratedQuestion

logger = logging.getLogger(__name__)

DIFFICULTY_GUIDANCE = {
    "easy": (
        "Pitch this at someone early in their career. Favour fundamentals and "
        "experience they can speak to directly over systems-design depth."
    ),
    "standard": (
        "Pitch this at the experience level the posting asks for. Expect "
        "working knowledge of the required skills, not mastery of all of them."
    ),
    "hard": (
        "Pitch this at the top of the range the posting allows. Probe trade-offs, "
        "failure modes and decisions the candidate had to defend."
    ),
}


def generate_questions(state: InterviewPrepState) -> dict:
    job = state["job"]
    count = state.get("question_count", 6)
    difficulty = state.get("difficulty", "standard")
    resume = state.get("resume_excerpt") or "No resume text available."

    prompt = f"""
    Generate exactly {count} interview questions for this job and candidate.

    ==================================================
    DIFFICULTY
    ==================================================

    {difficulty} — {DIFFICULTY_GUIDANCE.get(difficulty, DIFFICULTY_GUIDANCE["standard"])}

    ==================================================
    JOB
    ==================================================

    Title: {job.job_title}
    Company: {job.employer_name}
    Employment type: {job.employment_type or "Not specified"}
    Experience required: {job.experience_required or "Not specified"}
    Education required: {job.education_required or "Not specified"}

    Description:
    {job.job_description}

    Required skills:
    {chr(10).join(f"- {skill}" for skill in job.required_skills) or "- Not specified"}

    Preferred skills:
    {chr(10).join(f"- {skill}" for skill in job.preferred_skills) or "- Not specified"}

    Responsibilities:
    {chr(10).join(f"- {item}" for item in job.responsibilities) or "- Not specified"}

    Qualifications:
    {chr(10).join(f"- {item}" for item in job.qualifications) or "- Not specified"}

    ==================================================
    CANDIDATE RESUME
    ==================================================

    {resume}

    ==================================================
    OBJECTIVE
    ==================================================

    Produce the questions in the order they will be asked. Start with a warm-up
    about the candidate's own background, then work upward in difficulty.
    Ground the technical questions in this specific posting and in what the
    resume above actually shows.
    """

    result = question_generation_agent.invoke({
        "messages": [HumanMessage(content=prompt)]
    })

    questions = list(result["structured_response"].questions)

    if not questions:
        # A session with no questions cannot be interviewed, and the candidate
        # has already paid an attempt for it. Fall back rather than fail.
        logger.warning("Question generator returned nothing; using fallback set")
        questions = _fallback_questions(job, count)

    # The model is asked for an exact count and usually honours it. Trimming
    # keeps the rubric, the progress bar and the scoring math consistent when
    # it does not.
    return {"questions": questions[:count]}


def _fallback_questions(job, count: int) -> list[GeneratedQuestion]:
    questions = [
        GeneratedQuestion(
            question=(
                f"Walk me through your background and what draws you to the "
                f"{job.job_title} role at {job.employer_name}."
            ),
            kind="general",
        )
    ]

    for skill in job.required_skills:
        questions.append(
            GeneratedQuestion(
                question=(
                    f"Describe a project where you used {skill}. What was your "
                    f"specific role, and what would you do differently now?"
                ),
                kind="technical",
            )
        )

    questions.append(
        GeneratedQuestion(
            question=(
                "Tell me about a time a technical decision you made turned out "
                "to be wrong. How did you find out, and what did you do?"
            ),
            kind="behavioral",
        )
    )

    return questions[:count]

import logging

from langchain_core.messages import HumanMessage

from app.agents.career_coach import career_coach_agent
from app.graphs.resume.resume_state import ResumeState
from app.schemas.coaching import CoachingPlan

logger = logging.getLogger(__name__)


def build_coaching_plan(state: ResumeState) -> dict:
    """Turn a screening rejection into an actionable improvement plan.

    Runs only on the NOT_QUALIFIED branch. Previously that branch routed
    straight to END, so the applicant received nothing.
    """
    analysis = state["analysis"]
    job = state["applicant"].job_applied_details

    prompt = f"""
    The applicant did not pass resume screening for this job.

    ==================================================
    JOB
    ==================================================

    Title: {job.job_title}
    Company: {job.employer_name}
    Experience required: {job.experience_required or "Not specified"}
    Education required: {job.education_required or "Not specified"}

    Required skills:
    {chr(10).join(f"- {skill}" for skill in job.required_skills) or "- Not specified"}

    Preferred skills:
    {chr(10).join(f"- {skill}" for skill in job.preferred_skills) or "- Not specified"}

    ==================================================
    SCREENING RESULT
    ==================================================

    {analysis.model_dump_json(indent=2)}

    ==================================================
    OBJECTIVE
    ==================================================

    Produce a coaching plan that tells this applicant exactly what to fix, in
    what order, and roughly how long it will take. Ground every point in the
    screening result above.
    """

    try:
        result = career_coach_agent.invoke({
            "messages": [HumanMessage(content=prompt)]
        })
        coaching = result["structured_response"]
    except Exception:
        # Screening already succeeded. A coaching failure must not lose it, so
        # fall back to a plan derived directly from the analysis.
        logger.exception("Career coach agent failed; using fallback plan")
        coaching = _fallback_plan(analysis)

    return {"coaching": coaching}


def _fallback_plan(analysis) -> CoachingPlan:
    from app.schemas.coaching import LearningStep, SkillGap

    gaps = [
        SkillGap(
            skill=skill,
            severity="blocking",
            how_to_close=f"Build and ship a small project that uses {skill}.",
        )
        for skill in analysis.missing_required_skills
    ] + [
        SkillGap(
            skill=skill,
            severity="nice_to_have",
            how_to_close=f"Study the fundamentals of {skill}.",
        )
        for skill in analysis.missing_preferred_skills
    ]

    return CoachingPlan(
        summary=analysis.feedback,
        skill_gaps=gaps,
        resume_improvements=[],
        learning_path=[
            LearningStep(step=index + 1, goal=f"Close the gap in {gap.skill}.", estimated_weeks=3)
            for index, gap in enumerate(gaps[:5])
        ],
        encouragement=(
            "This is a gap you can close. Work through the items above and "
            "screen again to see the score move."
        ),
    )

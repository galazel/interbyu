import logging

from langchain_core.messages import HumanMessage

from app.agents.criteria_generator import criteria_generation_agent
from app.graphs.interview.interview_state import InterviewPrepState
from app.schemas.criteria import EvaluationCriterion

logger = logging.getLogger(__name__)

DEFAULT_CRITERIA = [
    EvaluationCriterion(
        criterion="Technical Knowledge",
        description=(
            "Correct, specific command of the technologies the role requires. "
            "A strong answer names real tools and explains how they were used."
        ),
        weight=35,
    ),
    EvaluationCriterion(
        criterion="Problem Solving",
        description=(
            "Structured reasoning toward a workable solution, including the "
            "trade-offs considered and rejected."
        ),
        weight=25,
    ),
    EvaluationCriterion(
        criterion="Communication Skills",
        description=(
            "Clear, organised explanation pitched at the listener. A strong "
            "answer can be followed without re-reading."
        ),
        weight=25,
    ),
    EvaluationCriterion(
        criterion="Confidence",
        description=(
            "Ownership of decisions and honest handling of the limits of their "
            "own knowledge, without bluffing."
        ),
        weight=15,
    ),
]


def generate_criteria(state: InterviewPrepState) -> dict:
    job = state["job"]
    questions = state.get("questions", [])

    question_list = "\n".join(
        f"{index + 1}. [{question.kind}] {question.question}"
        for index, question in enumerate(questions)
    ) or "No questions were generated."

    prompt = f"""
    Build the evaluation rubric for this interview.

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

    ==================================================
    QUESTIONS THAT WILL BE ASKED
    ==================================================

    {question_list}

    ==================================================
    OBJECTIVE
    ==================================================

    Produce between four and six criteria that another AI evaluator will apply
    to every answer above. Weight them by how much each competency actually
    matters for this role, and make the weights total exactly 100.
    """

    try:
        result = criteria_generation_agent.invoke({
            "messages": [HumanMessage(content=prompt)]
        })
        criteria = list(result["structured_response"].criteria)
    except Exception:
        # The questions are already generated and the attempt is already spent.
        # A rubric failure must not throw that away.
        logger.exception("Criteria generator failed; using the default rubric")
        criteria = list(DEFAULT_CRITERIA)

    if not criteria:
        logger.warning("Criteria generator returned nothing; using the default rubric")
        criteria = list(DEFAULT_CRITERIA)

    return {"criteria": _normalize_weights(criteria)}


def _normalize_weights(criteria: list[EvaluationCriterion]) -> list[EvaluationCriterion]:
    """Force the weights to total exactly 100.

    Every score in the product is a percentage of this rubric. The prompt asks
    for a total of 100 and the model usually complies, but "usually" would mean
    two attempts at the same job are scored on different scales and cannot be
    compared — which is the entire point of retrying.
    """
    total = sum(criterion.weight for criterion in criteria)

    if total == 100:
        return criteria

    if total <= 0:
        logger.warning("Rubric weights totalled %s; falling back to equal weights", total)
        share, remainder = divmod(100, len(criteria))
        return [
            criterion.model_copy(
                update={"weight": share + (1 if index < remainder else 0)}
            )
            for index, criterion in enumerate(criteria)
        ]

    logger.info("Rescaling rubric weights from %s to 100", total)
    rescaled = [
        criterion.model_copy(
            update={"weight": round(criterion.weight * 100 / total)}
        )
        for criterion in criteria
    ]

    # Rounding leaves a drift of a point or two. Put it on the heaviest
    # criterion, where it changes the ranking least.
    drift = 100 - sum(criterion.weight for criterion in rescaled)
    if drift:
        heaviest = max(range(len(rescaled)), key=lambda index: rescaled[index].weight)
        rescaled[heaviest] = rescaled[heaviest].model_copy(
            update={"weight": max(0, rescaled[heaviest].weight + drift)}
        )

    return rescaled

"""Score one answer against the session rubric.

Request-scoped rather than a graph node: a turn is a single LLM call whose
inputs all come from the database row, so a StateGraph around it would add
ceremony and no behaviour.

Everything the model returns about numbers is repaired before it is trusted.
The rubric is the contract, and a score that exceeds its weight would silently
break comparability between attempts.
"""

import logging

from langchain_core.messages import HumanMessage

from app.agents.answer_evaluator import answer_evaluation_agent
from app.schemas.criteria import EvaluationCriterion
from app.schemas.evaluation_response import CriterionScore, EvaluationResponse
from app.schemas.job_details import JobDetail

logger = logging.getLogger(__name__)

# Below this, an answer is not a serious attempt and does not deserve an LLM call.
MIN_SERIOUS_ANSWER_CHARS = 15

# Turns the evaluator could not score carry `scored=False` and are excluded
# from the overall score, rather than counting a service outage as a zero.


def evaluate_answer(
    *,
    job: JobDetail,
    question: str,
    answer: str,
    criteria: list[EvaluationCriterion],
) -> EvaluationResponse:
    stripped = answer.strip()

    if len(stripped) < MIN_SERIOUS_ANSWER_CHARS:
        return _empty_answer_evaluation(question, stripped, criteria)

    rubric = "\n".join(
        f"- {criterion.criterion} (max {criterion.weight}): {criterion.description}"
        for criterion in criteria
    )

    prompt = f"""
    Score this single interview answer against the rubric.

    ==================================================
    ROLE
    ==================================================

    {job.job_title} at {job.employer_name}
    Experience expected: {job.experience_required or "Not specified"}

    ==================================================
    RUBRIC
    ==================================================

    {rubric}

    ==================================================
    QUESTION
    ==================================================

    {question}

    ==================================================
    CANDIDATE'S ANSWER
    ==================================================

    {stripped}

    ==================================================
    OBJECTIVE
    ==================================================

    Score every criterion above, using its exact name and staying within its
    maximum. Ground every strength, weakness and suggestion in what the
    candidate actually said.
    """

    try:
        result = answer_evaluation_agent.invoke({
            "messages": [HumanMessage(content=prompt)]
        })
        evaluation = result["structured_response"]
    except Exception:
        # The candidate's answer is already recorded. Losing the turn because
        # the evaluator was unavailable would cost them the attempt.
        logger.exception("Answer evaluator failed for question %r", question[:80])
        return _unscored_evaluation(question, stripped, criteria)

    return _repair(evaluation, question, stripped, criteria)


def _repair(
    evaluation: EvaluationResponse,
    question: str,
    answer: str,
    criteria: list[EvaluationCriterion],
) -> EvaluationResponse:
    """Force the returned scores back onto the rubric.

    Models drop criteria, invent new ones, exceed a weight, and report a
    `total_score` that does not match their own breakdown. Each of those is
    corrected here so downstream aggregation can trust the numbers.
    """
    by_name = {
        score.criterion.strip().casefold(): score
        for score in evaluation.criterion_scores
    }

    repaired: list[CriterionScore] = []
    for criterion in criteria:
        score = by_name.get(criterion.criterion.strip().casefold())

        if score is None:
            logger.info(
                "Evaluator omitted criterion %r; scoring it zero", criterion.criterion
            )
            repaired.append(
                CriterionScore(
                    criterion=criterion.criterion,
                    weight=criterion.weight,
                    score=0.0,
                    feedback="The evaluator did not assess this criterion.",
                )
            )
            continue

        repaired.append(
            CriterionScore(
                criterion=criterion.criterion,
                weight=criterion.weight,
                score=min(max(score.score, 0.0), float(criterion.weight)),
                feedback=score.feedback,
            )
        )

    total = round(sum(score.score for score in repaired), 2)

    return evaluation.model_copy(
        update={
            # Echo back what was actually asked and answered. The model
            # sometimes paraphrases these, and the transcript must be verbatim.
            "question": question,
            "applicant_answer": answer,
            "criterion_scores": repaired,
            "total_score": total,
            "passed": total >= 60,
            # Only the two fallbacks below may clear this.
            "scored": True,
        }
    )


def _empty_answer_evaluation(
    question: str, answer: str, criteria: list[EvaluationCriterion]
) -> EvaluationResponse:
    return EvaluationResponse(
        question=question,
        applicant_answer=answer,
        criterion_scores=[
            CriterionScore(
                criterion=criterion.criterion,
                weight=criterion.weight,
                score=0.0,
                feedback="No substantive answer was given.",
            )
            for criterion in criteria
        ],
        total_score=0.0,
        strengths=[],
        weaknesses=["The question was left effectively unanswered."],
        suggestions=[
            "Answer in full, even when unsure. In a real interview, saying what "
            "you would try and where you would look scores far better than silence."
        ],
        overall_feedback=(
            "This answer was too short to assess. Give the reasoning behind your "
            "answer, not just a conclusion."
        ),
        passed=False,
    )


def _unscored_evaluation(
    question: str, answer: str, criteria: list[EvaluationCriterion]
) -> EvaluationResponse:
    """Used when the evaluator itself is unavailable.

    Scored zero but explicitly labelled, so the final result can exclude these
    turns rather than quietly counting them against the candidate.
    """
    return EvaluationResponse(
        question=question,
        applicant_answer=answer,
        criterion_scores=[
            CriterionScore(
                criterion=criterion.criterion,
                weight=criterion.weight,
                score=0.0,
                feedback="Not scored — the evaluator was unavailable.",
            )
            for criterion in criteria
        ],
        total_score=0.0,
        strengths=[],
        weaknesses=[],
        suggestions=[],
        overall_feedback=(
            "This answer could not be scored because the evaluation service was "
            "unavailable. It has been excluded from your overall score."
        ),
        passed=False,
        scored=False,
    )

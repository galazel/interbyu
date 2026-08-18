"""Interview engine: lifecycle, ownership, and the scoring arithmetic.

The agents are stubbed throughout. What is under test is the machinery around
them — turn ordering, persistence, tenant scoping, rubric normalisation and the
aggregation math — none of which should depend on a live model.
"""

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.auth.dependencies import get_current_user, get_optional_user
from app.db.base import Base
from app.db.models import ApplicationSimulation, ExternalJob, User
from app.db.session import get_session
from app.schemas.criteria import CriteriaResponse, EvaluationCriterion
from app.schemas.evaluation_response import CriterionScore, EvaluationResponse
from app.schemas.interview import InterviewSummary
from app.schemas.question_response import GeneratedQuestion, QuestionResponse

QUESTION_COUNT = 3

RUBRIC = [
    EvaluationCriterion(
        criterion="Technical Knowledge",
        description="Command of the required technologies.",
        weight=60,
    ),
    EvaluationCriterion(
        criterion="Communication Skills",
        description="Clarity of explanation.",
        weight=40,
    ),
]


class StubAgent:
    """Stands in for a create_agent() result."""

    def __init__(self, factory):
        self.factory = factory
        self.calls = 0
        self.prompts: list[str] = []

    def invoke(self, payload):
        self.calls += 1
        self.prompts.append(payload["messages"][0].content)
        return {"structured_response": self.factory(self.prompts[-1])}


def _answer_evaluation(prompt: str) -> EvaluationResponse:
    """Score the answer by its length, so tests can steer the score."""
    answer = prompt.split("CANDIDATE'S ANSWER", 1)[1]
    strong = "Kubernetes" in answer

    return EvaluationResponse(
        question="stub",
        applicant_answer="stub",
        criterion_scores=[
            CriterionScore(
                criterion="Technical Knowledge",
                weight=60,
                score=48.0 if strong else 12.0,
                feedback="stub",
            ),
            CriterionScore(
                criterion="Communication Skills",
                weight=40,
                score=32.0 if strong else 8.0,
                feedback="stub",
            ),
        ],
        total_score=0.0,  # Recomputed by the repair step; deliberately wrong here.
        strengths=["Named specific tools"] if strong else [],
        weaknesses=[] if strong else ["Vague and unspecific"],
        suggestions=["Quantify the outcome"],
        overall_feedback="stub feedback",
        passed=strong,
    )


@pytest.fixture(autouse=True)
def agents(monkeypatch):
    """Replace every LLM call in the interview path with a deterministic stub."""
    import app.agents.interview_summarizer as summarizer_module
    import app.graphs.interview.evaluate_answer as evaluate_module
    import app.graphs.interview.generate_criteria as criteria_module
    import app.graphs.interview.generate_questions as questions_module

    questions = StubAgent(
        lambda _prompt: QuestionResponse(
            questions=[
                GeneratedQuestion(question=f"Question {index + 1}?", kind="technical")
                for index in range(QUESTION_COUNT)
            ]
        )
    )
    criteria = StubAgent(lambda _prompt: CriteriaResponse(criteria=RUBRIC))
    evaluator = StubAgent(_answer_evaluation)
    summarizer = StubAgent(
        lambda _prompt: InterviewSummary(
            strengths=["Clear on fundamentals"],
            weaknesses=["Light on distributed systems"],
            recommendation="Go deeper on Kubernetes before the real interview.",
            learning_path=[],
        )
    )

    monkeypatch.setattr(questions_module, "question_generation_agent", questions)
    monkeypatch.setattr(criteria_module, "criteria_generation_agent", criteria)
    monkeypatch.setattr(evaluate_module, "answer_evaluation_agent", evaluator)
    monkeypatch.setattr(summarizer_module, "interview_summary_agent", summarizer)

    from app.core.config import settings

    monkeypatch.setattr(settings, "interview_question_count", QUESTION_COUNT)

    return {
        "questions": questions,
        "criteria": criteria,
        "evaluator": evaluator,
        "summarizer": summarizer,
    }


@pytest_asyncio.fixture
async def sessionmaker_fixture():
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    yield async_sessionmaker(engine, expire_on_commit=False)

    await engine.dispose()


@pytest_asyncio.fixture
async def fixtures(sessionmaker_fixture):
    async with sessionmaker_fixture() as session:
        alice = User(cognito_sub="sub-alice", email="alice@example.com")
        bob = User(cognito_sub="sub-bob", email="bob@example.com")
        job = ExternalJob(
            provider="sample",
            external_job_id="sample-be-001",
            title="Senior Backend Engineer",
            company="Northwind",
            description="Python, Kubernetes, AWS.",
            skills=["Python", "Kubernetes"],
            requirements=["5+ years backend"],
            experience_level="senior",
        )
        session.add_all([alice, bob, job])
        await session.commit()
        return {"alice": alice.id, "bob": bob.id, "job": job.id}


@pytest.fixture
def make_client(sessionmaker_fixture):
    from main import app

    def _make(user_id: str | None = None):
        async def override_session():
            async with sessionmaker_fixture() as session:
                try:
                    yield session
                    await session.commit()
                except Exception:
                    await session.rollback()
                    raise

        async def override_current():
            if user_id is None:
                from fastapi import HTTPException

                raise HTTPException(status_code=401, detail="Authentication required.")
            async with sessionmaker_fixture() as session:
                return await session.get(User, user_id)

        async def override_optional():
            if user_id is None:
                return None
            async with sessionmaker_fixture() as session:
                return await session.get(User, user_id)

        app.dependency_overrides[get_session] = override_session
        app.dependency_overrides[get_current_user] = override_current
        app.dependency_overrides[get_optional_user] = override_optional
        return TestClient(app, raise_server_exceptions=False)

    yield _make
    app.dependency_overrides.clear()


def start(client, job_id, **kwargs):
    return client.post("/api/interviews", json={"job_id": job_id, **kwargs})


def answer_all(client, session_id, text="I ran Kubernetes in production for three years."):
    last = None
    for _ in range(QUESTION_COUNT):
        last = client.post(f"/api/interviews/{session_id}/answers", json={"answer": text})
        assert last.status_code == 200, last.text
    return last


class TestStart:
    def test_returns_first_question(self, make_client, fixtures):
        response = start(make_client(fixtures["alice"]), fixtures["job"])

        assert response.status_code == 201, response.text
        body = response.json()
        assert body["question"]["index"] == 0
        assert body["question"]["question"] == "Question 1?"
        assert body["total_questions"] == QUESTION_COUNT
        assert body["answered_count"] == 0

    def test_question_audio_text_accompanies_the_question(self, make_client, fixtures):
        body = start(make_client(fixtures["alice"]), fixtures["job"]).json()

        # Text-to-speech happens in the browser; the server only supplies words.
        assert body["question_audio_text"] == body["question"]["question"]

    def test_requires_authentication(self, make_client, fixtures):
        assert start(make_client(), fixtures["job"]).status_code == 401

    def test_unknown_job_is_404(self, make_client, fixtures):
        assert start(make_client(fixtures["alice"]), "does-not-exist").status_code == 404

    def test_difficulty_defaults_to_the_job_seniority(self, make_client, fixtures, agents):
        start(make_client(fixtures["alice"]), fixtures["job"])

        # The posting is senior, so the generator must be told to pitch it hard.
        assert "hard" in agents["questions"].prompts[0]

    def test_explicit_difficulty_overrides_the_default(self, make_client, fixtures, agents):
        start(make_client(fixtures["alice"]), fixtures["job"], difficulty="easy")

        assert "easy" in agents["questions"].prompts[0]

    def test_retry_creates_a_second_attempt_on_one_simulation(
        self, make_client, fixtures, sessionmaker_fixture
    ):
        client = make_client(fixtures["alice"])
        start(client, fixtures["job"])
        start(client, fixtures["job"])

        attempts = client.get("/api/interviews").json()
        assert [a["attempt_number"] for a in attempts] == [2, 1]

        import asyncio

        async def simulations():
            from sqlalchemy import func, select

            async with sessionmaker_fixture() as session:
                return await session.scalar(
                    select(func.count()).select_from(ApplicationSimulation)
                )

        # Retrying is a new attempt on the same journey, not a new journey.
        assert asyncio.get_event_loop().run_until_complete(simulations()) == 1


class TestOwnership:
    def test_another_user_cannot_read_the_session(self, make_client, fixtures):
        session_id = start(make_client(fixtures["alice"]), fixtures["job"]).json()[
            "session_id"
        ]

        response = make_client(fixtures["bob"]).get(f"/api/interviews/{session_id}")

        # 404 rather than 403: a 403 would confirm the id is real.
        assert response.status_code == 404

    def test_another_user_cannot_answer_the_session(self, make_client, fixtures):
        session_id = start(make_client(fixtures["alice"]), fixtures["job"]).json()[
            "session_id"
        ]

        response = make_client(fixtures["bob"]).post(
            f"/api/interviews/{session_id}/answers", json={"answer": "Let me in"}
        )

        assert response.status_code == 404

    def test_history_only_lists_your_own_attempts(self, make_client, fixtures):
        start(make_client(fixtures["alice"]), fixtures["job"])

        assert make_client(fixtures["bob"]).get("/api/interviews").json() == []


class TestTurns:
    def test_answering_advances_to_the_next_question(self, make_client, fixtures):
        client = make_client(fixtures["alice"])
        session_id = start(client, fixtures["job"]).json()["session_id"]

        body = client.post(
            f"/api/interviews/{session_id}/answers", json={"answer": "I used Kubernetes."}
        ).json()

        assert body["question"]["index"] == 1
        assert body["answered_count"] == 1
        assert body["feedback"]["turn_index"] == 0

    def test_feedback_echoes_the_real_question_and_answer(self, make_client, fixtures):
        client = make_client(fixtures["alice"])
        session_id = start(client, fixtures["job"]).json()["session_id"]

        evaluation = client.post(
            f"/api/interviews/{session_id}/answers",
            json={"answer": "I ran Kubernetes at scale."},
        ).json()["feedback"]["evaluation"]

        # The transcript must be verbatim, not the model's paraphrase.
        assert evaluation["question"] == "Question 1?"
        assert evaluation["applicant_answer"] == "I ran Kubernetes at scale."

    def test_total_score_is_recomputed_from_the_breakdown(self, make_client, fixtures):
        client = make_client(fixtures["alice"])
        session_id = start(client, fixtures["job"]).json()["session_id"]

        evaluation = client.post(
            f"/api/interviews/{session_id}/answers",
            json={"answer": "I ran Kubernetes at scale."},
        ).json()["feedback"]["evaluation"]

        # The stub reported 0.0; the sum of its own criteria is 80.
        assert evaluation["total_score"] == 80.0
        assert evaluation["passed"] is True

    def test_resuming_returns_the_current_position(self, make_client, fixtures):
        client = make_client(fixtures["alice"])
        session_id = start(client, fixtures["job"]).json()["session_id"]
        client.post(f"/api/interviews/{session_id}/answers", json={"answer": "Kubernetes."})

        body = client.get(f"/api/interviews/{session_id}").json()

        assert body["answered_count"] == 1
        assert body["question"]["index"] == 1

    def test_short_answer_scores_zero_without_calling_the_evaluator(
        self, make_client, fixtures, agents
    ):
        client = make_client(fixtures["alice"])
        session_id = start(client, fixtures["job"]).json()["session_id"]

        evaluation = client.post(
            f"/api/interviews/{session_id}/answers", json={"answer": "dunno"}
        ).json()["feedback"]["evaluation"]

        assert evaluation["total_score"] == 0.0
        assert agents["evaluator"].calls == 0

    def test_answering_past_the_last_question_is_rejected(self, make_client, fixtures):
        client = make_client(fixtures["alice"])
        session_id = start(client, fixtures["job"]).json()["session_id"]
        answer_all(client, session_id)

        response = client.post(
            f"/api/interviews/{session_id}/answers", json={"answer": "One more."}
        )

        assert response.status_code == 409


class TestFinish:
    def test_scores_are_aggregated_across_turns(self, make_client, fixtures):
        client = make_client(fixtures["alice"])
        session_id = start(client, fixtures["job"]).json()["session_id"]
        answer_all(client, session_id)

        result = client.post(f"/api/interviews/{session_id}/finish").json()

        assert result["status"] == "completed"
        assert result["overall_score"] == 80.0
        assert result["answered_count"] == QUESTION_COUNT

    def test_headline_scores_bucket_by_criterion_name(self, make_client, fixtures):
        client = make_client(fixtures["alice"])
        session_id = start(client, fixtures["job"]).json()["session_id"]
        answer_all(client, session_id)

        result = client.post(f"/api/interviews/{session_id}/finish").json()

        assert result["technical_score"] == 80.0
        assert result["communication_score"] == 80.0
        # Nothing in this rubric measures these, so they are absent, not zero.
        assert result["confidence_score"] is None
        assert result["problem_solving_score"] is None

    def test_weakest_criterion_is_listed_first(self, make_client, fixtures):
        client = make_client(fixtures["alice"])
        session_id = start(client, fixtures["job"]).json()["session_id"]
        # A weak answer scores 12/60 technical against 8/40 communication.
        answer_all(client, session_id, text="I have read about this topic before.")

        result = client.post(f"/api/interviews/{session_id}/finish").json()

        assert result["criterion_scores"][0]["criterion"] == "Technical Knowledge"
        assert result["criterion_scores"][0]["percent"] == 20.0

    def test_finishing_early_scores_only_what_was_answered(self, make_client, fixtures):
        client = make_client(fixtures["alice"])
        session_id = start(client, fixtures["job"]).json()["session_id"]
        client.post(
            f"/api/interviews/{session_id}/answers",
            json={"answer": "I ran Kubernetes in production for three years."},
        )

        result = client.post(f"/api/interviews/{session_id}/finish").json()

        # One of three answered, scored on that one — not penalised for the rest.
        assert result["answered_count"] == 1
        assert result["overall_score"] == 80.0

    def test_finishing_is_idempotent(self, make_client, fixtures):
        client = make_client(fixtures["alice"])
        session_id = start(client, fixtures["job"]).json()["session_id"]
        answer_all(client, session_id)

        first = client.post(f"/api/interviews/{session_id}/finish").json()
        second = client.post(f"/api/interviews/{session_id}/finish").json()

        assert first["overall_score"] == second["overall_score"]
        assert first["session_id"] == second["session_id"]

    def test_unanswered_interview_is_abandoned_and_refunded(
        self, make_client, fixtures, sessionmaker_fixture
    ):
        client = make_client(fixtures["alice"])
        session_id = start(client, fixtures["job"]).json()["session_id"]

        result = client.post(f"/api/interviews/{session_id}/finish").json()

        assert result["status"] == "abandoned"
        assert result["overall_score"] == 0.0

        import asyncio

        async def credit_consumed():
            from app.db.models import InterviewSession

            async with sessionmaker_fixture() as session:
                row = await session.get(InterviewSession, session_id)
                return row.credit_consumed

        # An attempt nobody took must not cost the candidate an attempt.
        assert asyncio.get_event_loop().run_until_complete(credit_consumed()) is False

    def test_answers_are_rejected_after_finishing(self, make_client, fixtures):
        client = make_client(fixtures["alice"])
        session_id = start(client, fixtures["job"]).json()["session_id"]
        answer_all(client, session_id)
        client.post(f"/api/interviews/{session_id}/finish")

        response = client.post(
            f"/api/interviews/{session_id}/answers", json={"answer": "Late answer."}
        )

        assert response.status_code == 409

    def test_result_is_readable_after_finishing(self, make_client, fixtures):
        client = make_client(fixtures["alice"])
        session_id = start(client, fixtures["job"]).json()["session_id"]
        answer_all(client, session_id)
        client.post(f"/api/interviews/{session_id}/finish")

        result = client.get(f"/api/interviews/{session_id}/result").json()

        assert len(result["turns"]) == QUESTION_COUNT
        assert result["recommendation"]


class TestSummariserFailure:
    def test_scores_survive_a_summariser_outage(self, make_client, fixtures, agents):
        def explode(_payload):
            raise RuntimeError("summariser down")

        agents["summarizer"].invoke = explode

        client = make_client(fixtures["alice"])
        session_id = start(client, fixtures["job"]).json()["session_id"]
        answer_all(client, session_id)

        result = client.post(f"/api/interviews/{session_id}/finish").json()

        # The narrative degrades to one derived from the turns; the score stands.
        assert result["overall_score"] == 80.0
        assert result["recommendation"]


class TestEvaluatorFailure:
    def test_unscored_turns_are_excluded_not_counted_as_zero(
        self, make_client, fixtures, agents
    ):
        client = make_client(fixtures["alice"])
        session_id = start(client, fixtures["job"]).json()["session_id"]

        client.post(
            f"/api/interviews/{session_id}/answers",
            json={"answer": "I ran Kubernetes at scale."},
        )

        def explode(_payload):
            raise RuntimeError("evaluator down")

        agents["evaluator"].invoke = explode

        second = client.post(
            f"/api/interviews/{session_id}/answers",
            json={"answer": "I also designed the deployment pipeline."},
        ).json()

        assert second["feedback"]["evaluation"]["scored"] is False

        result = client.post(f"/api/interviews/{session_id}/finish").json()

        # 80 from the one scored turn. Averaging in the outage would give 40.
        assert result["overall_score"] == 80.0

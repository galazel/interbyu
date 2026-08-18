"""Job API: auth boundaries, tenant scoping, caching and provider fallback."""

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.auth.dependencies import get_current_user, get_optional_user
from app.db.base import Base
from app.db.models import ExternalJob, SavedJob, User
from app.db.session import get_session
from app.services.jobs.provider import ProviderUnavailable

RAW_JOBS = [
    {
        "job_id": "ext-1",
        "job_title": "Senior Python Engineer",
        "employer_name": "Northwind",
        "job_description": "Python, PostgreSQL and Kubernetes on AWS.",
        "job_city": "Manila",
        "job_country": "PH",
        "job_is_remote": True,
        "job_apply_link": "https://employer.example/apply/1",
        "job_publisher": "LinkedIn",
    },
    {
        "job_id": "ext-2",
        "job_title": "Junior Frontend Developer",
        "employer_name": "Pixelworks",
        "job_description": "React and TypeScript. Entry level welcome.",
        "job_city": "Cebu",
        "job_country": "PH",
        "job_apply_link": "https://employer.example/apply/2",
        "job_publisher": "Indeed",
    },
]


class FakeProvider:
    name = "jsearch"

    def __init__(self, jobs=None, fail=False):
        self.jobs = jobs if jobs is not None else RAW_JOBS
        self.fail = fail
        self.search_calls = 0

    async def search(self, query):
        self.search_calls += 1
        if self.fail:
            raise ProviderUnavailable("provider down")
        return self.jobs

    async def fetch(self, external_job_id):
        if self.fail:
            raise ProviderUnavailable("provider down")
        return next((j for j in self.jobs if j["job_id"] == external_job_id), None)


@pytest_asyncio.fixture
async def sessionmaker_fixture():
    """One in-memory SQLite database shared across the test's connections."""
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
async def users(sessionmaker_fixture):
    async with sessionmaker_fixture() as session:
        alice = User(cognito_sub="sub-alice", email="alice@example.com")
        bob = User(cognito_sub="sub-bob", email="bob@example.com")
        session.add_all([alice, bob])
        await session.commit()
        return {"alice": alice.id, "bob": bob.id}


@pytest.fixture
def provider(monkeypatch):
    fake = FakeProvider()
    import app.services.jobs.service as service_module

    monkeypatch.setattr(service_module, "get_provider", lambda: fake)
    return fake


@pytest.fixture
def no_cache(monkeypatch):
    """Cache disabled by default so provider behaviour is observable."""
    import app.services.jobs.service as service_module

    store: dict = {}

    async def fake_get(key):
        return store.get(key)

    async def fake_set(key, value, ttl):
        store[key] = value

    monkeypatch.setattr(service_module, "cache_get", fake_get)
    monkeypatch.setattr(service_module, "cache_set", fake_set)
    return store


@pytest.fixture
def make_client(sessionmaker_fixture, provider, no_cache):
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


class TestSearch:
    def test_anonymous_search_works(self, make_client):
        response = make_client().get("/api/jobs/search", params={"q": "python"})

        assert response.status_code == 200
        body = response.json()
        assert len(body["items"]) == 2
        assert body["items"][0]["title"] == "Senior Python Engineer"

    def test_results_are_normalized_not_raw_provider_shape(self, make_client):
        item = make_client().get("/api/jobs/search").json()["items"][0]

        assert "job_title" not in item
        assert item["skills"]
        # The employer link survives normalization.
        assert item["source_url"] == "https://employer.example/apply/1"
        assert item["publisher"] == "LinkedIn"

    def test_jobs_are_persisted_for_reuse(self, make_client, sessionmaker_fixture):
        make_client().get("/api/jobs/search")

        import asyncio

        async def count():
            async with sessionmaker_fixture() as session:
                from sqlalchemy import func, select

                return await session.scalar(select(func.count()).select_from(ExternalJob))

        assert asyncio.run(count()) == 2

    def test_repeated_search_is_served_from_cache(self, make_client, provider):
        client = make_client()
        client.get("/api/jobs/search", params={"q": "python"})
        second = client.get("/api/jobs/search", params={"q": "python"})

        assert provider.search_calls == 1
        assert second.json()["cached"] is True

    def test_different_filters_are_cached_separately(self, make_client, provider):
        client = make_client()
        client.get("/api/jobs/search", params={"q": "python"})
        client.get("/api/jobs/search", params={"q": "java"})

        assert provider.search_calls == 2

    def test_upsert_is_idempotent(self, make_client, sessionmaker_fixture, no_cache):
        client = make_client()
        client.get("/api/jobs/search", params={"q": "a"})
        no_cache.clear()
        client.get("/api/jobs/search", params={"q": "b"})

        import asyncio

        async def count():
            async with sessionmaker_fixture() as session:
                from sqlalchemy import func, select

                return await session.scalar(select(func.count()).select_from(ExternalJob))

        # Same provider ids: updated in place, not duplicated.
        assert asyncio.run(count()) == 2

    def test_invalid_experience_value_rejected(self, make_client):
        response = make_client().get("/api/jobs/search", params={"experience": "wizard"})
        assert response.status_code == 422


class TestProviderFallback:
    def test_falls_back_to_stored_jobs_when_provider_is_down(
        self, make_client, provider, no_cache
    ):
        client = make_client()
        client.get("/api/jobs/search", params={"q": "Senior"})  # seeds the store
        no_cache.clear()

        provider.fail = True
        response = client.get("/api/jobs/search", params={"q": "Senior"})

        assert response.status_code == 200
        body = response.json()
        assert len(body["items"]) >= 1
        # The UI must be able to say results are not fresh.
        assert body["stale_as_of"] is not None


class TestAuthBoundaries:
    def test_saved_jobs_requires_auth(self, make_client):
        assert make_client().get("/api/jobs/saved").status_code == 401

    def test_saving_requires_auth(self, make_client):
        assert make_client().put("/api/jobs/some-id/save").status_code == 401

    def test_interactions_require_auth(self, make_client):
        response = make_client().post(
            "/api/jobs/some-id/interactions", params={"kind": "apply_clicked"}
        )
        assert response.status_code == 401

    def test_search_is_public(self, make_client):
        assert make_client().get("/api/jobs/search").status_code == 200


class TestTenantScoping:
    """Saved jobs must be scoped in SQL, never fetched globally and filtered
    in the client."""

    def test_users_only_see_their_own_saved_jobs(self, make_client, users):
        alice = make_client(users["alice"])
        job_id = alice.get("/api/jobs/search").json()["items"][0]["id"]

        assert alice.put(f"/api/jobs/{job_id}/save").status_code == 204

        alice_saved = alice.get("/api/jobs/saved").json()
        assert [j["id"] for j in alice_saved] == [job_id]

        bob = make_client(users["bob"])
        assert bob.get("/api/jobs/saved").json() == []

    def test_is_saved_flag_is_per_user(self, make_client, users):
        alice = make_client(users["alice"])
        job_id = alice.get("/api/jobs/search").json()["items"][0]["id"]
        alice.put(f"/api/jobs/{job_id}/save")

        assert alice.get(f"/api/jobs/{job_id}").json()["is_saved"] is True

        bob = make_client(users["bob"])
        assert bob.get(f"/api/jobs/{job_id}").json()["is_saved"] is False

    def test_unsave_only_affects_the_caller(self, make_client, users, sessionmaker_fixture):
        alice = make_client(users["alice"])
        job_id = alice.get("/api/jobs/search").json()["items"][0]["id"]
        alice.put(f"/api/jobs/{job_id}/save")

        bob = make_client(users["bob"])
        bob.put(f"/api/jobs/{job_id}/save")
        assert bob.delete(f"/api/jobs/{job_id}/save").status_code == 204

        # Alice's bookmark is untouched.
        assert len(make_client(users["alice"]).get("/api/jobs/saved").json()) == 1

    def test_saving_is_idempotent(self, make_client, users):
        alice = make_client(users["alice"])
        job_id = alice.get("/api/jobs/search").json()["items"][0]["id"]

        alice.put(f"/api/jobs/{job_id}/save")
        alice.put(f"/api/jobs/{job_id}/save")

        assert len(alice.get("/api/jobs/saved").json()) == 1


class TestJobDetail:
    def test_unknown_job_returns_404(self, make_client):
        assert make_client().get("/api/jobs/does-not-exist").status_code == 404

    def test_detail_includes_full_description(self, make_client):
        client = make_client()
        job_id = client.get("/api/jobs/search").json()["items"][0]["id"]

        body = client.get(f"/api/jobs/{job_id}").json()
        assert body["description"]
        assert "description_preview" in body

    def test_interaction_recorded(self, make_client, users, sessionmaker_fixture):
        client = make_client(users["alice"])
        job_id = client.get("/api/jobs/search").json()["items"][0]["id"]

        response = client.post(
            f"/api/jobs/{job_id}/interactions", params={"kind": "apply_clicked"}
        )
        assert response.status_code == 204

    def test_invalid_interaction_kind_rejected(self, make_client, users):
        client = make_client(users["alice"])
        job_id = client.get("/api/jobs/search").json()["items"][0]["id"]

        response = client.post(f"/api/jobs/{job_id}/interactions", params={"kind": "hack"})
        assert response.status_code == 422

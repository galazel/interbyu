"""Sample job fallback.

The demo has to work without a paid provider key, but demo data must never be
mistakable for a live posting.
"""

import pytest

from app.schemas.job_search import JobSearchQuery
from app.services.jobs.provider import FallbackProvider, ProviderUnavailable, provider_for
from app.services.jobs.sample_data import SAMPLE_JOBS


@pytest.fixture
def provider():
    return FallbackProvider()


def query(**kwargs) -> JobSearchQuery:
    return JobSearchQuery(**{"q": "developer", "page": 1, **kwargs})


class TestWithoutAKey:
    @pytest.fixture(autouse=True)
    def no_key(self, monkeypatch):
        from app.core.config import settings

        monkeypatch.setattr(settings, "jsearch_api_key", None)

    async def test_search_serves_samples_instead_of_failing(self, provider):
        results = await provider.search(query())

        assert results
        assert all(job["job_id"].startswith("sample-") for job in results)

    async def test_samples_are_filtered_by_query(self, provider):
        results = await provider.search(query(q="kotlin"))

        assert [job["job_title"] for job in results] == ["Mobile Engineer (Kotlin)"]

    async def test_remote_filter_is_honoured(self, provider):
        results = await provider.search(query(remote_only=True))

        assert results
        assert all(job["job_is_remote"] for job in results)

    async def test_a_query_matching_nothing_still_shows_the_catalogue(self, provider):
        # An empty demo reads as broken software rather than as an empty search.
        results = await provider.search(query(q="underwater basket weaving"))

        assert len(results) == len(SAMPLE_JOBS)

    async def test_later_pages_are_empty(self, provider):
        assert await provider.search(query(page=2)) == []

    async def test_detail_resolves_a_sample_id(self, provider):
        job = await provider.fetch("sample-be-001")

        assert job is not None
        assert job["job_title"] == "Senior Backend Engineer"

    async def test_detail_of_an_unknown_id_is_none(self, provider):
        assert await provider.fetch("ext-does-not-exist") is None

    async def test_samples_are_labelled_as_sample_data(self, provider):
        results = await provider.search(query())

        # The fallback answers under the live provider's name, so the label has
        # to come from the record. Demo data must stay identifiable in the
        # database once a real key is added later.
        assert all(provider_for(job) == "sample" for job in results)

    async def test_live_records_keep_the_live_provider_name(self):
        assert provider_for({"job_id": "ext-1"}) == "jsearch"


class TestWithAKey:
    @pytest.fixture(autouse=True)
    def with_key(self, monkeypatch):
        from app.core.config import settings

        monkeypatch.setattr(settings, "jsearch_api_key", "test-key")

    async def test_live_results_are_used_when_the_provider_answers(
        self, provider, monkeypatch
    ):
        async def live_search(_query):
            return [{"job_id": "ext-1", "job_title": "Real Job"}]

        monkeypatch.setattr(provider._live, "search", live_search)

        results = await provider.search(query())

        assert [job["job_title"] for job in results] == ["Real Job"]

    async def test_an_empty_live_result_is_not_replaced_by_samples(
        self, provider, monkeypatch
    ):
        async def live_search(_query):
            return []

        monkeypatch.setattr(provider._live, "search", live_search)

        # No matches is a real answer. Substituting samples here would tell the
        # candidate a job exists when the provider said none does.
        assert await provider.search(query()) == []

    async def test_samples_take_over_when_the_provider_is_down(
        self, provider, monkeypatch
    ):
        async def live_search(_query):
            raise ProviderUnavailable("provider down")

        monkeypatch.setattr(provider._live, "search", live_search)

        results = await provider.search(query())

        assert results
        assert all(job["job_id"].startswith("sample-") for job in results)

    async def test_sample_ids_never_reach_the_live_provider(self, provider, monkeypatch):
        async def live_fetch(_id):
            raise AssertionError("sample ids must not be sent upstream")

        monkeypatch.setattr(provider._live, "fetch", live_fetch)

        job = await provider.fetch("sample-fe-002")

        assert job["employer_name"] == "Lumen Health"

"""Job provider seam.

JSearch's terms, pricing and coverage are outside our control, so callers depend
on this protocol rather than on the vendor. Adding another source is a new class.
"""

import asyncio
import logging
import random
from typing import Any, Protocol

import httpx

from app.core.config import settings
from app.schemas.job_search import JobSearchQuery
from app.services.jobs.normalization import map_date_posted, map_employment_type
from app.services.jobs.sample_data import SAMPLE_PROVIDER, fetch_sample, search_samples

logger = logging.getLogger(__name__)


class ProviderUnavailable(RuntimeError):
    """The upstream provider could not serve this request."""


class ProviderNotConfigured(ProviderUnavailable):
    pass


class JobProvider(Protocol):
    name: str

    async def search(self, query: JobSearchQuery) -> list[dict[str, Any]]: ...

    async def fetch(self, external_job_id: str) -> dict[str, Any] | None: ...


class _CircuitBreaker:
    """Stops hammering a provider that is clearly down."""

    def __init__(self, threshold: int = 5, reset_after: float = 60.0):
        self.threshold = threshold
        self.reset_after = reset_after
        self._failures = 0
        self._opened_at: float | None = None

    @property
    def is_open(self) -> bool:
        if self._opened_at is None:
            return False
        if (asyncio.get_event_loop().time() - self._opened_at) > self.reset_after:
            self.reset()
            return False
        return True

    def record_failure(self) -> None:
        self._failures += 1
        if self._failures >= self.threshold:
            self._opened_at = asyncio.get_event_loop().time()

    def reset(self) -> None:
        self._failures = 0
        self._opened_at = None


class JSearchProvider:
    name = "jsearch"

    def __init__(self) -> None:
        self._breaker = _CircuitBreaker()

    def _headers(self) -> dict[str, str]:
        if not settings.jsearch_api_key:
            raise ProviderNotConfigured(
                "JSEARCH_API_KEY is not set. Job search is unavailable."
            )
        return {"X-API-Key": settings.jsearch_api_key}

    def _build_params(self, query: JobSearchQuery) -> dict[str, Any]:
        terms = [query.q]
        if query.location:
            terms.append(f"in {query.location}")
        # Experience is not a provider filter; fold it into the query text.
        if query.experience:
            terms.append(query.experience)

        params: dict[str, Any] = {
            "query": " ".join(t for t in terms if t).strip() or "developer jobs",
            "page": query.page,
            "num_pages": 1,
        }

        if query.date_posted:
            params["date_posted"] = map_date_posted(query.date_posted)
        if query.remote_only:
            params["remote_jobs_only"] = True
        if query.country:
            params["country"] = query.country.lower()

        employment = map_employment_type(query.employment_type)
        if employment:
            params["employment_types"] = employment

        return params

    async def _get(self, path: str, params: dict[str, Any]) -> dict[str, Any]:
        if self._breaker.is_open:
            raise ProviderUnavailable("Job provider is temporarily unavailable.")

        headers = self._headers()
        last_error: Exception | None = None

        async with httpx.AsyncClient(
            base_url=settings.jsearch_base_url,
            timeout=settings.jsearch_timeout_seconds,
        ) as client:
            for attempt in range(settings.jsearch_max_retries + 1):
                try:
                    response = await client.get(path, params=params, headers=headers)

                    if response.status_code == 429:
                        retry_after = response.headers.get("retry-after")
                        delay = (
                            float(retry_after)
                            if retry_after and retry_after.isdigit()
                            else 0.5 * (2**attempt) + random.uniform(0, 0.1)
                        )
                        if attempt < settings.jsearch_max_retries:
                            await asyncio.sleep(delay)
                            continue

                    response.raise_for_status()
                    self._breaker.reset()
                    return response.json()

                except httpx.HTTPStatusError as exc:
                    last_error = exc
                    # Only server errors are worth retrying.
                    if exc.response.status_code < 500:
                        break
                except (httpx.TimeoutException, httpx.TransportError) as exc:
                    last_error = exc

                if attempt < settings.jsearch_max_retries:
                    await asyncio.sleep(0.5 * (2**attempt) + random.uniform(0, 0.1))

        self._breaker.record_failure()
        logger.warning("JSearch request failed: %s", last_error)
        raise ProviderUnavailable("Could not reach the job provider.") from last_error

    @staticmethod
    def _items(payload: dict[str, Any]) -> list[dict[str, Any]]:
        data = payload.get("data") if isinstance(payload, dict) else payload
        return data if isinstance(data, list) else []

    async def search(self, query: JobSearchQuery) -> list[dict[str, Any]]:
        return self._items(await self._get("/search-v2", self._build_params(query)))

    async def fetch(self, external_job_id: str) -> dict[str, Any] | None:
        payload = await self._get("/job-details", {"job_id": external_job_id})
        items = self._items(payload)
        return items[0] if items else None


class SampleProvider:
    """Seeded postings. Never fails, never calls out."""

    name = SAMPLE_PROVIDER

    async def search(self, query: JobSearchQuery) -> list[dict[str, Any]]:
        return search_samples(query)

    async def fetch(self, external_job_id: str) -> dict[str, Any] | None:
        return fetch_sample(external_job_id)


class FallbackProvider:
    """Serves live postings, and sample postings when it cannot.

    Without this, no JSearch key means a 503 on the first screen of the app and
    nothing downstream — screening, interviews, results — can be reached at all.
    A demo deployment is worth more than an honest error page here, provided the
    sample data is labelled, which it is: these records carry the `sample`
    provider and `sample-` ids all the way through.
    """

    name = "jsearch"

    def __init__(self) -> None:
        self._live = JSearchProvider()
        self._sample = SampleProvider()

    @property
    def _live_configured(self) -> bool:
        return bool(settings.jsearch_api_key)

    async def search(self, query: JobSearchQuery) -> list[dict[str, Any]]:
        if not self._live_configured:
            return await self._sample.search(query)
        try:
            results = await self._live.search(query)
        except ProviderUnavailable as exc:
            logger.warning("Job provider unavailable, serving sample jobs: %s", exc)
            return await self._sample.search(query)
        # An empty live result is a real answer, not a failure. Only substitute
        # when the provider could not answer at all.
        return results

    async def fetch(self, external_job_id: str) -> dict[str, Any] | None:
        # Sample ids are ours; the live provider has never heard of them.
        if external_job_id.startswith("sample-"):
            return await self._sample.fetch(external_job_id)

        if not self._live_configured:
            return None

        try:
            return await self._live.fetch(external_job_id)
        except ProviderUnavailable as exc:
            logger.warning("Job detail unavailable for %s: %s", external_job_id, exc)
            return None


def provider_for(raw: dict[str, Any]) -> str:
    """Which provider a single record actually came from.

    The fallback provider answers under the live provider's name, so asking it
    would label every sample posting `jsearch`. That matters: the stored
    provider is how demo data is told apart from real data afterwards, and it
    is half of the (provider, external_job_id) uniqueness key.
    """
    if str(raw.get("job_id") or "").startswith("sample-"):
        return SAMPLE_PROVIDER
    return get_provider().name


_provider: JobProvider | None = None


def get_provider() -> JobProvider:
    global _provider
    if _provider is None:
        _provider = FallbackProvider()
    return _provider


def reset_provider() -> None:
    """Drop the cached provider. Tests change settings between cases."""
    global _provider
    _provider = None

"""Upstream LLM failures, mapped to something the API can answer with.

Lives here rather than in a service because both resume screening and the
interview need it, and neither should import the other's internals.
"""

import logging

logger = logging.getLogger(__name__)


class AIProviderUnavailable(RuntimeError):
    """The upstream LLM rejected or could not serve the request."""

    def __init__(self, message: str, *, retryable: bool = False):
        super().__init__(message)
        self.retryable = retryable


def as_provider_error(exc: Exception) -> AIProviderUnavailable | None:
    """Map an upstream LLM failure to a domain error, if that is what it is.

    Returns None for anything else, so callers re-raise real bugs instead of
    reporting them to the user as a provider outage.
    """
    try:
        from groq import APIConnectionError, AuthenticationError, RateLimitError
    except ImportError:  # pragma: no cover
        return None

    if isinstance(exc, AuthenticationError):
        return AIProviderUnavailable(
            "The AI provider rejected the configured API key. "
            "Check GROQ_API_KEY in backend/.env."
        )
    if isinstance(exc, RateLimitError):
        return AIProviderUnavailable(
            "The AI provider is rate limiting requests. Try again shortly.",
            retryable=True,
        )
    if isinstance(exc, APIConnectionError):
        return AIProviderUnavailable(
            "Could not reach the AI provider.", retryable=True
        )
    return None

"""Amazon Cognito JWT verification.

Identity is derived from the token server-side. A client-supplied user id is
never trusted, and there is no way to forge a verified identity here.

There IS a way to run without Cognito at all — `AUTH_MODE=demo`, handled in
`app.auth.dependencies`, which resolves a self-asserted browser id to an
anonymous user so the product can be demonstrated without an identity provider.
That path never reaches this module. Keep it that way: nothing here should
learn to mint claims without a signature, because a bypass that lives next to
the verifier is the kind that survives into production by accident.
"""

import logging
import time
from dataclasses import dataclass
from typing import Any

import httpx
from jose import jwt
from jose.exceptions import JWTError

from app.core.config import settings

logger = logging.getLogger(__name__)


class AuthNotConfigured(RuntimeError):
    """Cognito settings are absent, so no token can be verified."""


class InvalidToken(ValueError):
    """The token failed verification."""


@dataclass(frozen=True)
class TokenClaims:
    sub: str
    email: str | None
    username: str | None
    raw: dict[str, Any]


class _JWKSCache:
    def __init__(self) -> None:
        self._keys: list[dict] | None = None
        self._fetched_at: float = 0.0

    def _is_fresh(self) -> bool:
        return (
            self._keys is not None
            and (time.monotonic() - self._fetched_at) < settings.jwks_cache_seconds
        )

    async def get(self, *, force: bool = False) -> list[dict]:
        if not force and self._is_fresh():
            return self._keys  # type: ignore[return-value]

        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(settings.cognito_jwks_url)
            response.raise_for_status()
            self._keys = response.json()["keys"]
            self._fetched_at = time.monotonic()

        return self._keys  # type: ignore[return-value]

    def clear(self) -> None:
        self._keys = None
        self._fetched_at = 0.0


jwks_cache = _JWKSCache()


async def _find_key(kid: str) -> dict:
    for key in await jwks_cache.get():
        if key["kid"] == kid:
            return key

    # Cognito rotates signing keys. An unknown kid is worth exactly one refetch.
    for key in await jwks_cache.get(force=True):
        if key["kid"] == kid:
            return key

    raise InvalidToken("Token signing key is not recognised.")


async def verify_token(token: str) -> TokenClaims:
    if not settings.cognito_configured:
        raise AuthNotConfigured(
            "Cognito is not configured. Set COGNITO_REGION, COGNITO_USER_POOL_ID "
            "and COGNITO_CLIENT_ID."
        )

    try:
        header = jwt.get_unverified_header(token)
    except JWTError as exc:
        raise InvalidToken("Malformed token.") from exc

    kid = header.get("kid")
    if not kid:
        raise InvalidToken("Token header has no key id.")

    key = await _find_key(kid)

    try:
        claims = jwt.decode(
            token,
            key,
            algorithms=["RS256"],
            issuer=settings.cognito_issuer,
            # Access tokens carry client_id rather than aud, so audience is
            # checked explicitly below instead of by the decoder.
            options={"verify_aud": False},
        )
    except JWTError as exc:
        raise InvalidToken(f"Token rejected: {exc}") from exc

    token_use = claims.get("token_use")
    if token_use not in ("id", "access"):
        raise InvalidToken("Unexpected token_use.")

    audience = claims.get("aud") if token_use == "id" else claims.get("client_id")
    if audience != settings.cognito_client_id:
        raise InvalidToken("Token was not issued for this application.")

    sub = claims.get("sub")
    if not sub:
        raise InvalidToken("Token has no subject.")

    return TokenClaims(
        sub=sub,
        email=claims.get("email"),
        username=claims.get("cognito:username") or claims.get("username"),
        raw=claims,
    )

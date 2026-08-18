import re
from datetime import datetime, timezone
from typing import Annotated, Optional

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.cognito import AuthNotConfigured, InvalidToken, TokenClaims, verify_token
from app.core.config import settings
from app.db.models import User
from app.db.session import get_session

bearer = HTTPBearer(auto_error=False)
optional_bearer = HTTPBearer(auto_error=False)

# Demo identities are namespaced so they can never collide with a real Cognito
# `sub`, and so they can be found and purged in one query later.
DEMO_SUB_PREFIX = "demo:"

# The browser generates this itself (a UUID in localStorage). Constrained here
# because it is written into a database column and echoed back in logs.
DEMO_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{8,64}$")


async def _claims_from(credentials: HTTPAuthorizationCredentials | None) -> TokenClaims:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        return await verify_token(credentials.credentials)
    except AuthNotConfigured as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except InvalidToken as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


async def _upsert_user(session: AsyncSession, claims: TokenClaims) -> User:
    """Resolve the token's `sub` to a local user, creating it on first sight.

    `sub` is the join key; the client never supplies an id.
    """
    user = await session.scalar(select(User).where(User.cognito_sub == claims.sub))

    if user is None:
        user = User(
            cognito_sub=claims.sub,
            email=claims.email or f"{claims.sub}@users.noreply.interbyu",
            full_name=claims.username,
        )
        session.add(user)

    user.last_login_at = datetime.now(timezone.utc)
    if claims.email and user.email != claims.email:
        user.email = claims.email

    await session.flush()
    return user


def _demo_claims(demo_id: str | None) -> TokenClaims:
    """Build claims for a browser that has never signed in.

    There is no verification here and none is possible: the id is self-asserted.
    Whoever holds it is that demo user. This is why demo mode is opt-in via
    AUTH_MODE and must not be used for real candidate data.
    """
    if not demo_id or not DEMO_ID_PATTERN.match(demo_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Missing or malformed X-Demo-Id header. The client should "
                "generate a UUID once and send it with every request."
            ),
        )

    return TokenClaims(
        sub=f"{DEMO_SUB_PREFIX}{demo_id}",
        email=f"{demo_id}@demo.interbyu",
        username="Guest",
        raw={"demo": True},
    )


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    session: Annotated[AsyncSession, Depends(get_session)],
    x_demo_id: Annotated[str | None, Header()] = None,
) -> User:
    if settings.demo_auth:
        return await _upsert_user(session, _demo_claims(x_demo_id))

    claims = await _claims_from(credentials)
    return await _upsert_user(session, claims)


async def get_optional_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(optional_bearer)],
    session: Annotated[AsyncSession, Depends(get_session)],
    x_demo_id: Annotated[str | None, Header()] = None,
) -> Optional[User]:
    """For endpoints browsable anonymously, richer when identified."""
    if settings.demo_auth:
        # A missing id here is fine — the endpoint is browsable either way.
        if not x_demo_id or not DEMO_ID_PATTERN.match(x_demo_id):
            return None
        return await _upsert_user(session, _demo_claims(x_demo_id))

    if credentials is None:
        return None
    try:
        claims = await verify_token(credentials.credentials)
    except (AuthNotConfigured, InvalidToken):
        return None
    return await _upsert_user(session, claims)


CurrentUser = Annotated[User, Depends(get_current_user)]
OptionalUser = Annotated[Optional[User], Depends(get_optional_user)]
DbSession = Annotated[AsyncSession, Depends(get_session)]

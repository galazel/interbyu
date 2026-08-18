"""Cognito token verification.

Tokens are signed with a throwaway RSA key so the full RS256 path runs without
contacting AWS.
"""

import time

import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from jose import jwt
from jose.utils import base64url_encode

from app.auth import cognito
from app.auth.cognito import AuthNotConfigured, InvalidToken, verify_token
from app.core.config import settings

REGION = "ap-southeast-1"
POOL_ID = "ap-southeast-1_Test123"
CLIENT_ID = "test-client-id"
KID = "test-key-1"


def _int_to_b64(value: int) -> str:
    length = (value.bit_length() + 7) // 8
    return base64url_encode(value.to_bytes(length, "big")).decode()


@pytest.fixture(scope="module")
def keypair():
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    numbers = private.public_key().public_numbers()
    jwk = {
        "kty": "RSA",
        "kid": KID,
        "use": "sig",
        "alg": "RS256",
        "n": _int_to_b64(numbers.n),
        "e": _int_to_b64(numbers.e),
    }
    pem = private.private_bytes(
        encoding=__import__("cryptography.hazmat.primitives.serialization", fromlist=["x"]).Encoding.PEM,
        format=__import__("cryptography.hazmat.primitives.serialization", fromlist=["x"]).PrivateFormat.PKCS8,
        encryption_algorithm=__import__(
            "cryptography.hazmat.primitives.serialization", fromlist=["x"]
        ).NoEncryption(),
    ).decode()
    return {"pem": pem, "jwk": jwk}


@pytest.fixture
def configured(monkeypatch, keypair):
    monkeypatch.setattr(settings, "cognito_region", REGION)
    monkeypatch.setattr(settings, "cognito_user_pool_id", POOL_ID)
    monkeypatch.setattr(settings, "cognito_client_id", CLIENT_ID)

    async def fake_get(force: bool = False):
        return [keypair["jwk"]]

    monkeypatch.setattr(cognito.jwks_cache, "get", fake_get)
    return keypair


def make_token(keypair, **overrides):
    claims = {
        "sub": "user-sub-123",
        "iss": f"https://cognito-idp.{REGION}.amazonaws.com/{POOL_ID}",
        "aud": CLIENT_ID,
        "token_use": "id",
        "email": "user@example.com",
        "cognito:username": "testuser",
        "exp": int(time.time()) + 3600,
        "iat": int(time.time()),
    }
    claims.update(overrides)
    for key in [k for k, v in claims.items() if v is None]:
        del claims[key]

    return jwt.encode(claims, keypair["pem"], algorithm="RS256", headers={"kid": KID})


class TestValidTokens:
    async def test_id_token_accepted(self, configured):
        claims = await verify_token(make_token(configured))

        assert claims.sub == "user-sub-123"
        assert claims.email == "user@example.com"
        assert claims.username == "testuser"

    async def test_access_token_uses_client_id_not_aud(self, configured):
        """Cognito access tokens carry client_id rather than aud."""
        token = make_token(configured, token_use="access", aud=None, client_id=CLIENT_ID)

        assert (await verify_token(token)).sub == "user-sub-123"


class TestRejectedTokens:
    async def test_wrong_audience(self, configured):
        with pytest.raises(InvalidToken):
            await verify_token(make_token(configured, aud="someone-elses-app"))

    async def test_access_token_with_wrong_client_id(self, configured):
        token = make_token(
            configured, token_use="access", aud=None, client_id="other-app"
        )
        with pytest.raises(InvalidToken):
            await verify_token(token)

    async def test_wrong_issuer(self, configured):
        with pytest.raises(InvalidToken):
            await verify_token(make_token(configured, iss="https://evil.example"))

    async def test_expired(self, configured):
        with pytest.raises(InvalidToken):
            await verify_token(make_token(configured, exp=int(time.time()) - 60))

    async def test_unexpected_token_use(self, configured):
        with pytest.raises(InvalidToken):
            await verify_token(make_token(configured, token_use="refresh"))

    async def test_unknown_signing_key(self, configured):
        token = jwt.encode(
            {"sub": "x"}, configured["pem"], algorithm="RS256", headers={"kid": "other"}
        )
        with pytest.raises(InvalidToken):
            await verify_token(token)

    async def test_garbage_token(self, configured):
        with pytest.raises(InvalidToken):
            await verify_token("not-a-jwt")

    async def test_unsigned_none_algorithm_rejected(self, configured):
        """An attacker-supplied alg=none token must never be trusted.

        Hand-assembled, because a sane JWT library will not produce one.
        """
        import json

        header = base64url_encode(
            json.dumps({"alg": "none", "typ": "JWT", "kid": KID}).encode()
        ).decode()
        payload = base64url_encode(
            json.dumps({
                "sub": "attacker",
                "token_use": "id",
                "aud": CLIENT_ID,
                "iss": f"https://cognito-idp.{REGION}.amazonaws.com/{POOL_ID}",
                "exp": int(time.time()) + 3600,
            }).encode()
        ).decode()

        with pytest.raises(InvalidToken):
            await verify_token(f"{header}.{payload}.")

    async def test_token_signed_with_a_different_key_rejected(self, configured):
        """Right kid, wrong key — signature verification must catch it."""
        from cryptography.hazmat.primitives import serialization

        attacker = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        attacker_pem = attacker.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        ).decode()

        forged = jwt.encode(
            {
                "sub": "attacker",
                "token_use": "id",
                "aud": CLIENT_ID,
                "iss": f"https://cognito-idp.{REGION}.amazonaws.com/{POOL_ID}",
                "exp": int(time.time()) + 3600,
            },
            attacker_pem,
            algorithm="RS256",
            headers={"kid": KID},
        )

        with pytest.raises(InvalidToken):
            await verify_token(forged)


class TestNotConfigured:
    async def test_raises_rather_than_allowing_a_bypass(self, monkeypatch):
        """There is deliberately no local development bypass."""
        monkeypatch.setattr(settings, "cognito_region", None)
        monkeypatch.setattr(settings, "cognito_user_pool_id", None)
        monkeypatch.setattr(settings, "cognito_client_id", None)

        with pytest.raises(AuthNotConfigured):
            await verify_token("anything")

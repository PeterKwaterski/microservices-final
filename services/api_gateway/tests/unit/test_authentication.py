from unittest.mock import MagicMock, patch

import jwt
import pytest
from fastapi import HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials

from middleware.authentication import (
    decode_auth0_token,
    email_from_claims,
    get_current_user,
    jwks_client,
)
from schemas.emails import UserContext


pytestmark = pytest.mark.unit


@pytest.fixture(autouse=True)
def clear_jwks_cache():
    jwks_client.cache_clear()
    yield
    jwks_client.cache_clear()


def test_email_from_claims_prefers_email_key():
    assert email_from_claims({"email": "a@b.com", "yourapp.com/email": "c@d.com"}) == "a@b.com"


def test_email_from_claims_falls_back_to_custom_claim():
    assert email_from_claims({"yourapp.com/email": "c@d.com"}) == "c@d.com"


def test_email_from_claims_empty_when_missing():
    assert email_from_claims({}) == ""


def test_jwks_client_cached():
    first = jwks_client()
    second = jwks_client()
    assert first is second


def test_decode_auth0_token_missing_config(monkeypatch):
    monkeypatch.setattr("middleware.authentication.AUTH0_DOMAIN", None)
    monkeypatch.setattr("middleware.authentication.AUTH0_API_AUDIENCE", None)
    with pytest.raises(HTTPException) as exc:
        decode_auth0_token("token")
    assert exc.value.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR


def test_decode_auth0_token_jwks_failure():
    with patch("middleware.authentication.jwks_client") as mock_client:
        mock_client.return_value.get_signing_key_from_jwt.side_effect = jwt.PyJWTError("jwks down")
        with pytest.raises(HTTPException) as exc:
            decode_auth0_token("bad-token")
    assert exc.value.status_code == status.HTTP_503_SERVICE_UNAVAILABLE


def test_decode_auth0_token_success(monkeypatch):
    import config

    signing_key = MagicMock()
    signing_key.key = "secret-key"
    with patch("middleware.authentication.jwks_client") as mock_client:
        mock_client.return_value.get_signing_key_from_jwt.return_value = signing_key
        with patch("middleware.authentication.jwt.decode", return_value={"sub": "auth0|1"}) as mock_decode:
            claims = decode_auth0_token("good-token")
    assert claims["sub"] == "auth0|1"
    mock_decode.assert_called_once()
    call_kwargs = mock_decode.call_args.kwargs
    assert call_kwargs["algorithms"] == ["RS256"]
    assert call_kwargs["audience"] == config.AUTH0_API_AUDIENCE


def test_get_current_user_no_credentials():
    with pytest.raises(HTTPException) as exc:
        get_current_user(None)
    assert exc.value.status_code == status.HTTP_401_UNAUTHORIZED
    assert exc.value.headers.get("WWW-Authenticate") == "Bearer"


def test_get_current_user_empty_token():
    creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials="")
    with pytest.raises(HTTPException) as exc:
        get_current_user(creds)
    assert exc.value.status_code == status.HTTP_401_UNAUTHORIZED


def test_get_current_user_invalid_token():
    creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials="bad")
    with patch("middleware.authentication.decode_auth0_token", side_effect=jwt.InvalidTokenError("x")):
        with pytest.raises(HTTPException) as exc:
            get_current_user(creds)
    assert exc.value.status_code == status.HTTP_401_UNAUTHORIZED


def test_get_current_user_missing_sub():
    creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials="tok")
    with patch("middleware.authentication.decode_auth0_token", return_value={"email": "a@b.com"}):
        with pytest.raises(HTTPException) as exc:
            get_current_user(creds)
    assert exc.value.detail == "Token missing subject"


def test_get_current_user_builds_context_from_scope_string():
    creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials="tok")
    claims = {
        "sub": "auth0|u1",
        "email": "user@example.com",
        "scope": "read:emails",
    }
    with patch("middleware.authentication.decode_auth0_token", return_value=claims):
        user = get_current_user(creds)
    assert isinstance(user, UserContext)
    assert user.user_id == "auth0|u1"
    assert user.email == "user@example.com"
    assert user.scopes == "read:emails"
    assert user.access_token == "tok"


def test_get_current_user_permissions_list_becomes_scopes():
    creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials="tok")
    claims = {
        "sub": "auth0|u1",
        "email": "user@example.com",
        "permissions": ["read:emails", "write:emails"],
    }
    with patch("middleware.authentication.decode_auth0_token", return_value=claims):
        user = get_current_user(creds)
    assert user.scopes == "read:emails write:emails"

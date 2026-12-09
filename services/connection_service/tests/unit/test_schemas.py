from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from schemas.connections import (
    ConnectionListResponse,
    ConnectionSummary,
    RegisterConnectionRequest,
    SetGithubReposRequest,
    TokenBundleResponse,
)
from tests.constants import SAMPLE_CONNECTION_ID

pytestmark = pytest.mark.unit


def test_register_connection_request_accepts_mailbox_email():
    model = RegisterConnectionRequest(
        provider="google",
        mailbox_email="user@example.com",
        refresh_token="rt",
    )
    assert model.mailbox_email == "user@example.com"


def test_register_connection_request_accepts_account_key():
    model = RegisterConnectionRequest(
        provider="github",
        account_key="octocat",
        refresh_token="rt",
    )
    assert model.account_key == "octocat"


def test_connection_summary_round_trip():
    payload = {
        "id": str(SAMPLE_CONNECTION_ID),
        "account_key": "user@example.com",
        "mailbox_email": "user@example.com",
        "provider": "google",
        "status": "active",
        "capabilities": ["mail"],
    }
    model = ConnectionSummary.model_validate(payload)
    assert model.id == SAMPLE_CONNECTION_ID
    assert model.capabilities == ["mail"]


def test_token_bundle_response_parses_expiry():
    expires = datetime(2025, 6, 1, 12, 0, tzinfo=timezone.utc)
    model = TokenBundleResponse(
        provider="microsoft",
        account_key="user@example.com",
        refresh_token="rt",
        access_token="at",
        access_token_expires_at=expires,
        capabilities=["mail", "teams_chat"],
    )
    assert model.access_token_expires_at == expires


def test_set_github_repos_request_validates_items():
    with pytest.raises(ValidationError):
        SetGithubReposRequest.model_validate({"repos": [{"owner": "a"}]})


def test_connection_list_response_defaults_empty():
    model = ConnectionListResponse()
    assert model.items == []

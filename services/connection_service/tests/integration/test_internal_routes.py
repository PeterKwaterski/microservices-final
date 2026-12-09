from unittest.mock import AsyncMock, patch
from datetime import datetime, timezone

import pytest

from schemas.connections import TokenBundleResponse
from tests.constants import SAMPLE_CONNECTION_ID, USER_ID

pytestmark = pytest.mark.integration


def test_internal_token_by_account(client, service_headers):
    bundle = TokenBundleResponse(
        provider="google",
        account_key="user@example.com",
        refresh_token="rt",
        access_token="at",
        access_token_expires_at=datetime(2025, 1, 1, tzinfo=timezone.utc),
        capabilities=["mail"],
    )
    with patch(
        "routes.internal.svc.token_bundle_for_account",
        new=AsyncMock(return_value=bundle),
    ):
        response = client.get(
            "/internal/connections/token",
            params={"user_id": USER_ID, "account_key": "user@example.com"},
            headers=service_headers,
        )

    assert response.status_code == 200
    assert response.json()["refresh_token"] == "rt"


def test_internal_token_by_id_not_found(client, service_headers):
    with patch(
        "repositories.connections_repo.get_connection_by_id",
        new=AsyncMock(return_value=None),
    ):
        response = client.get(
            f"/internal/connections/{SAMPLE_CONNECTION_ID}/token",
            params={"user_id": USER_ID},
            headers=service_headers,
        )

    assert response.status_code == 404


def test_internal_github_repo_users(client, service_headers):
    with patch(
        "repositories.github_repos_repo.list_user_ids_for_repo",
        new=AsyncMock(return_value=["auth0|a", "auth0|b"]),
    ):
        response = client.get(
            "/internal/github/repo-users",
            params={"owner": "acme", "repo": "api"},
            headers=service_headers,
        )

    assert response.status_code == 200
    assert response.json()["user_ids"] == ["auth0|a", "auth0|b"]


def test_internal_github_grant_targets(client, service_headers):
    with patch(
        "repositories.github_repos_repo.list_all_grant_targets",
        new=AsyncMock(return_value=[{"user_id": USER_ID, "owner": "acme", "repo": "api"}]),
    ):
        response = client.get("/internal/github/grant-targets", headers=service_headers)

    assert response.status_code == 200
    assert len(response.json()["items"]) == 1

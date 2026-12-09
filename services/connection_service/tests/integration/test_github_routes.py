from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from db.models import GithubRepoGrant, ProviderConnection
from schemas.connections import GithubRepoGrantResponse, GithubRepoGrantItem

pytestmark = pytest.mark.integration


def test_list_github_repos_empty_without_connection(client, caller_headers):
    with patch(
        "routes.github.connections_repo.list_connections",
        new=AsyncMock(return_value=[]),
    ):
        response = client.get("/connections/github/repos", headers=caller_headers)

    assert response.status_code == 200
    assert response.json()["items"] == []


def test_set_github_repos_requires_active_github_connection(client, caller_headers):
    with patch(
        "routes.github.connections_repo.list_connections",
        new=AsyncMock(
            return_value=[
                ProviderConnection(
                    id=uuid4(),
                    user_id="u",
                    provider="google",
                    account_key="a@b.com",
                    status="active",
                    encrypted_refresh_token="x",
                )
            ]
        ),
    ):
        response = client.put(
            "/connections/github/repos",
            headers=caller_headers,
            json={"repos": [{"owner": "acme", "repo": "api"}]},
        )

    assert response.status_code == 404


def test_set_github_repos_returns_grants(client, caller_headers):
    conn_id = uuid4()
    gh_row = ProviderConnection(
        id=conn_id,
        user_id="u",
        provider="github",
        account_key="octocat",
        status="active",
        encrypted_refresh_token="x",
    )
    grant = GithubRepoGrant(connection_id=conn_id, owner="acme", repo="api", repo_id=1)
    expected = GithubRepoGrantResponse(items=[GithubRepoGrantItem(owner="acme", repo="api", repo_id=1)])

    with (
        patch(
            "routes.github.connections_repo.list_connections",
            new=AsyncMock(return_value=[gh_row]),
        ),
        patch(
            "routes.github.github_repos_repo.set_grants",
            new=AsyncMock(return_value=[grant]),
        ),
    ):
        response = client.put(
            "/connections/github/repos",
            headers=caller_headers,
            json={"repos": [{"owner": "acme", "repo": "api", "repo_id": 1}]},
        )

    assert response.status_code == 200
    assert response.json() == expected.model_dump(mode="json")


def test_list_github_repos_returns_grants(client, caller_headers):
    conn_id = uuid4()
    gh_row = ProviderConnection(
        id=conn_id,
        user_id="u",
        provider="github",
        account_key="octocat",
        status="active",
        encrypted_refresh_token="x",
    )
    grant = MagicMock()
    grant.owner = "acme"
    grant.repo = "api"
    grant.repo_id = 99

    with (
        patch(
            "routes.github.connections_repo.list_connections",
            new=AsyncMock(return_value=[gh_row]),
        ),
        patch(
            "routes.github.github_repos_repo.list_grants",
            new=AsyncMock(return_value=[grant]),
        ),
    ):
        response = client.get("/connections/github/repos", headers=caller_headers)

    assert response.status_code == 200
    assert response.json()["items"][0]["repo"] == "api"

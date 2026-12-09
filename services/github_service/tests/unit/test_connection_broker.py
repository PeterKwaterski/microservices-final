from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from clients.connection_broker import TokenBundle, fetch_tokens, list_granted_repos

pytestmark = pytest.mark.unit


@pytest.mark.asyncio
async def test_fetch_tokens_resolves_github_connection():
    connections_response = MagicMock()
    connections_response.raise_for_status = MagicMock()
    connections_response.json.return_value = {
        "items": [{"provider": "github", "account_key": "octocat"}],
    }
    token_response = MagicMock()
    token_response.raise_for_status = MagicMock()
    token_response.json.return_value = {
        "refresh_token": "rt",
        "access_token": "at",
        "account_key": "octocat",
    }
    mock_client = MagicMock()
    mock_client.get = AsyncMock(side_effect=[connections_response, token_response])
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with patch("clients.connection_broker.httpx2.AsyncClient", return_value=mock_client):
        bundle = await fetch_tokens("auth0|u1")

    assert bundle == TokenBundle(refresh_token="rt", access_token="at", account_key="octocat")


@pytest.mark.asyncio
async def test_fetch_tokens_raises_without_github():
    connections_response = MagicMock()
    connections_response.raise_for_status = MagicMock()
    connections_response.json.return_value = {"items": [{"provider": "google", "account_key": "a@b.com"}]}
    mock_client = MagicMock()
    mock_client.get = AsyncMock(return_value=connections_response)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with patch("clients.connection_broker.httpx2.AsyncClient", return_value=mock_client):
        with pytest.raises(RuntimeError, match="no github connection"):
            await fetch_tokens("auth0|u1")


@pytest.mark.asyncio
async def test_list_granted_repos_returns_empty_on_404():
    response = MagicMock()
    response.status_code = 404
    mock_client = MagicMock()
    mock_client.get = AsyncMock(return_value=response)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with patch("clients.connection_broker.httpx2.AsyncClient", return_value=mock_client):
        repos = await list_granted_repos("auth0|u1")

    assert repos == []

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from clients.connection_broker import TokenBundle

pytestmark = pytest.mark.integration


def test_create_issue_forbidden_without_grant(client, caller_headers):
    with (
        patch("main.list_granted_repos", new=AsyncMock(return_value=[])),
        patch("main.fetch_tokens", new=AsyncMock()),
    ):
        response = client.post(
            "/github/issues",
            headers=caller_headers,
            json={"owner": "acme", "repo": "api", "title": "Bug"},
        )

    assert response.status_code == 403


def test_create_issue_calls_github_and_persists(client, caller_headers):
    github_response = MagicMock()
    github_response.raise_for_status = MagicMock()
    github_response.json.return_value = {
        "number": 42,
        "title": "Bug",
        "state": "open",
        "body": "details",
        "html_url": "https://github.com/acme/api/issues/42",
    }
    mock_http = MagicMock()
    mock_http.post = AsyncMock(return_value=github_response)
    mock_http.__aenter__ = AsyncMock(return_value=mock_http)
    mock_http.__aexit__ = AsyncMock(return_value=False)

    no_existing_link = MagicMock()
    no_existing_link.mappings.return_value.first.return_value = None
    client.mock_session.execute = AsyncMock(return_value=no_existing_link)  # type: ignore[attr-defined]

    with (
        patch(
            "main.list_granted_repos",
            new=AsyncMock(return_value=[{"owner": "acme", "repo": "api"}]),
        ),
        patch(
            "main.fetch_tokens",
            new=AsyncMock(
                return_value=TokenBundle(
                    refresh_token="rt",
                    access_token="at",
                    account_key="octocat",
                )
            ),
        ),
        patch("main.httpx2.AsyncClient", return_value=mock_http),
    ):
        response = client.post(
            "/github/issues",
            headers=caller_headers,
            json={
                "owner": "acme",
                "repo": "api",
                "title": "Bug",
                "source_channel": "teams",
                "source_id": "msg-1",
            },
        )

    assert response.status_code == 200
    assert response.json()["number"] == 42
    assert client.mock_session.execute.await_count >= 1  # type: ignore[attr-defined]


def test_create_issue_is_idempotent_per_source_message(client, caller_headers):
    existing = MagicMock()
    existing.mappings.return_value.first.return_value = {"owner": "acme", "repo": "api", "issue_number": 7}
    client.mock_session.execute = AsyncMock(return_value=existing)  # type: ignore[attr-defined]
    github_client = MagicMock()

    with (
        patch("main.list_granted_repos", new=AsyncMock(return_value=[{"owner": "acme", "repo": "api"}])),
        patch("main.httpx2.AsyncClient", return_value=github_client),
    ):
        response = client.post(
            "/github/issues",
            headers=caller_headers,
            json={"owner": "acme", "repo": "api", "title": "Bug", "source_channel": "email", "source_id": "e-1"},
        )

    assert response.status_code == 200
    assert response.json() == {
        "owner": "acme", "repo": "api", "number": 7,
        "url": "https://github.com/acme/api/issues/7", "duplicate": True,
    }
    github_client.__aenter__.assert_not_called()  # GitHub API never called


def test_list_issues_returns_items(client, caller_headers):
    mock_result = MagicMock()
    mock_result.mappings.return_value.all.return_value = [
        {
            "owner": "acme",
            "repo": "api",
            "issue_number": 1,
            "title": "Bug",
            "state": "open",
            "updated_at": "2025-01-01T00:00:00+00:00",
        }
    ]
    client.mock_session.execute = AsyncMock(return_value=mock_result)  # type: ignore[attr-defined]

    response = client.get("/github/issues", headers=caller_headers)

    assert response.status_code == 200
    assert len(response.json()["items"]) == 1


def test_stats_aggregates_counts(client, caller_headers):
    client.mock_session.execute = AsyncMock(  # type: ignore[attr-defined]
        return_value=MagicMock(all=lambda: [("open", 3), ("closed", 7)])
    )

    response = client.get("/github/stats", headers=caller_headers)

    assert response.status_code == 200
    assert response.json() == {"open_issues": 3, "closed_issues": 7}


def test_browse_repos_filters_query(client, caller_headers):
    github_response = MagicMock()
    github_response.raise_for_status = MagicMock()
    github_response.json.return_value = [
        {"id": 1, "full_name": "acme/api", "name": "api", "owner": {"login": "acme"}, "private": False},
        {"id": 2, "full_name": "acme/web", "name": "web", "owner": {"login": "acme"}, "private": True},
    ]
    mock_http = MagicMock()
    mock_http.get = AsyncMock(return_value=github_response)
    mock_http.__aenter__ = AsyncMock(return_value=mock_http)
    mock_http.__aexit__ = AsyncMock(return_value=False)

    with (
        patch(
            "main.fetch_tokens",
            new=AsyncMock(
                return_value=TokenBundle(refresh_token="rt", access_token="at", account_key="octocat")
            ),
        ),
        patch("main.httpx2.AsyncClient", return_value=mock_http),
    ):
        response = client.get("/github/repos/browse", headers=caller_headers, params={"q": "api"})

    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) == 1
    assert items[0]["repo"] == "api"


def test_webhook_ignores_incomplete_payload(client):
    response = client.post(
        "/webhooks/github",
        content=json.dumps({"action": "opened"}),
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 200
    assert response.json()["ok"] is True


def test_webhook_processes_issue_for_subscribers(client):
    payload = {
        "action": "opened",
        "issue": {"number": 9, "title": "T", "state": "open", "body": "b"},
        "repository": {"name": "api", "owner": {"login": "acme"}},
    }

    with (
        patch("main.list_user_ids_for_repo", new=AsyncMock(return_value=["auth0|u1"])),
        patch("main._kafka_issue_event", new=AsyncMock()),
    ):
        response = client.post(
            "/webhooks/github",
            content=json.dumps(payload),
            headers={"Content-Type": "application/json"},
        )

    assert response.status_code == 200
    assert client.mock_session.commit.await_count == 1  # type: ignore[attr-defined]


def test_webhook_rejects_unsigned_requests_when_secret_configured(client, monkeypatch):
    import main

    monkeypatch.setattr(main, "GITHUB_WEBHOOK_SECRET", "s3cret")
    response = client.post(
        "/webhooks/github",
        content=json.dumps({"action": "opened"}),
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 401


def test_webhook_accepts_correctly_signed_requests(client, monkeypatch):
    import hashlib
    import hmac

    import main

    monkeypatch.setattr(main, "GITHUB_WEBHOOK_SECRET", "s3cret")
    body = json.dumps({"action": "opened"}).encode()
    signature = "sha256=" + hmac.new(b"s3cret", body, hashlib.sha256).hexdigest()
    response = client.post(
        "/webhooks/github",
        content=body,
        headers={"Content-Type": "application/json", "X-Hub-Signature-256": signature},
    )
    assert response.status_code == 200

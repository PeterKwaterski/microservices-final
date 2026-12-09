from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from worker.poll_issues import poll_granted_repos_once

pytestmark = pytest.mark.unit


@pytest.mark.asyncio
async def test_poll_granted_repos_once_no_targets():
    with patch("worker.poll_issues.list_poll_targets", new=AsyncMock(return_value=[])):
        await poll_granted_repos_once()


@pytest.mark.asyncio
async def test_poll_granted_repos_once_skips_user_without_token():
    targets = [{"user_id": "u1", "owner": "acme", "repo": "api"}]
    mock_session = AsyncMock()
    mock_cm = MagicMock()
    mock_cm.__aenter__ = AsyncMock(return_value=mock_session)
    mock_cm.__aexit__ = AsyncMock(return_value=False)

    with (
        patch("worker.poll_issues.list_poll_targets", new=AsyncMock(return_value=targets)),
        patch("worker.poll_issues.init_db", new=AsyncMock()),
        patch("worker.poll_issues.async_session_factory", MagicMock(return_value=mock_cm)),
        patch(
            "worker.poll_issues.fetch_tokens",
            new=AsyncMock(side_effect=RuntimeError("no github connection")),
        ),
    ):
        await poll_granted_repos_once()

    mock_session.commit.assert_awaited_once()

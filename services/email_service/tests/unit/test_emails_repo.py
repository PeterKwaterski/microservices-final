from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy.engine import Result

from repositories.emails_repo import get_emails
from tests.constants import USER_ID


pytestmark = pytest.mark.unit


@pytest.mark.asyncio
async def test_get_emails_returns_rows_and_total():
    session = AsyncMock()
    summary = MagicMock()
    summary.received_at = MagicMock()

    count_result = MagicMock()
    count_result.scalar_one.return_value = 2

    list_result = MagicMock()
    list_result.all.return_value = [(summary, MagicMock())]

    session.execute = AsyncMock(side_effect=[count_result, list_result])

    rows, total = await get_emails(session, USER_ID, page=1, page_size=20)

    assert total == 2
    assert len(rows) == 1
    assert session.execute.await_count == 2


@pytest.mark.asyncio
async def test_get_emails_get_email_detail_exists_for_tdd():
    import repositories.emails_repo as repo

    assert hasattr(repo, "get_email_detail"), (
        "Add repositories.emails_repo.get_email_detail(session, user_id, email_id) for TDD"
    )


@pytest.mark.asyncio
async def test_get_emails_get_thread_for_email_exists_for_tdd():
    import repositories.emails_repo as repo

    assert hasattr(repo, "get_thread_for_email"), (
        "Add repositories.emails_repo.get_thread_for_email(session, user_id, email_id) for TDD"
    )
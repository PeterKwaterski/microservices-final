from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID

import pytest

from middleware.internal_auth import CallerContext
from repositories.emails_repo import EmailListRow
from schemas.emails import EmailDetail, EmailListResponse, ThreadResponse
from services.email_service import retrieve_email, retrieve_emails, retrieve_thread, to_email_summary
from tests.constants import SAMPLE_EMAIL_ID, SAMPLE_THREAD_ID, USER_ID


pytestmark = pytest.mark.unit


def _summary_orm():
    row = MagicMock()
    row.email_id = SAMPLE_EMAIL_ID
    row.subject = "Hello"
    row.from_address = "from@example.com"
    row.to_address = "to@example.com"
    row.snippet = "snippet"
    row.received_at = datetime(2025, 1, 15, 12, 0, tzinfo=timezone.utc)
    row.read = False
    return row


def test_to_email_summary_maps_nullable_fields():
    mapped = to_email_summary(EmailListRow(summary=_summary_orm(), thread_id=SAMPLE_THREAD_ID))
    assert mapped.subject == "Hello"
    assert mapped.thread_id == SAMPLE_THREAD_ID


@pytest.mark.asyncio
async def test_retrieve_emails_calls_repo_with_caller_scope():
    caller = CallerContext(user_id=USER_ID, email=None, authorization=None)
    session = MagicMock()
    list_row = EmailListRow(summary=_summary_orm(), thread_id=SAMPLE_THREAD_ID)

    with patch(
        "services.email_service.get_emails",
        new=AsyncMock(return_value=([list_row], 1)),
    ) as mock_get:
        result = await retrieve_emails(caller, session, page=2, page_size=10, folder="inbox", query="hi")

    assert isinstance(result, EmailListResponse)
    assert result.total == 1
    assert result.page == 2
    assert result.page_size == 10
    assert len(result.items) == 1
    mock_get.assert_awaited_once_with(
        session,
        USER_ID,
        page=2,
        page_size=10,
        folder="inbox",
        query="hi",
    )


@pytest.mark.asyncio
async def test_retrieve_email_returns_detail_from_repo():
    """Implement retrieve_email using repositories.emails_repo.get_email_detail."""
    caller = CallerContext(user_id=USER_ID, email=None, authorization=None)
    session = MagicMock()
    detail = EmailDetail(
        summary=MagicMock(),
        cc="",
        bcc="",
        body_text="x",
        body_html="",
        attachments=[],
    )

    with patch(
        "repositories.emails_repo.get_email_detail",
        new=AsyncMock(return_value=detail),
        create=True,
    ):
        result = await retrieve_email(caller, session, SAMPLE_EMAIL_ID)

    assert result == detail


@pytest.mark.asyncio
async def test_retrieve_thread_returns_thread_from_repo():
    caller = CallerContext(user_id=USER_ID, email=None, authorization=None)
    session = MagicMock()
    thread = ThreadResponse(thread_id=SAMPLE_THREAD_ID, messages=[])

    with patch(
        "repositories.emails_repo.get_thread_for_email",
        new=AsyncMock(return_value=thread),
        create=True,
    ):
        result = await retrieve_thread(caller, session, SAMPLE_EMAIL_ID)

    assert result.thread_id == SAMPLE_THREAD_ID
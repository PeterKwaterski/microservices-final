from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from middleware.internal_auth import CallerContext
from repositories.emails_repo import EmailDetailRow, EmailListRow, ThreadRow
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
    row.connection_mailbox_email = "user@example.com"
    row.agent_category = None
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
        mailbox_email=None,
        folder_semantic=None,
    )


@pytest.mark.asyncio
async def test_retrieve_email_returns_detail_from_repo():
    caller = CallerContext(user_id=USER_ID, email=None, authorization=None)
    session = MagicMock()
    body = MagicMock()
    body.cc = ""
    body.bcc = None
    body.body_text = "x"
    body.body_html = ""
    detail_row = EmailDetailRow(
        summary=_summary_orm(),
        body=body,
        thread_id=SAMPLE_THREAD_ID,
    )

    with patch(
        "services.email_service.get_email",
        new=AsyncMock(return_value=detail_row),
    ) as mock_get:
        result = await retrieve_email(caller, session, SAMPLE_EMAIL_ID)

    assert isinstance(result, EmailDetail)
    assert result.body_text == "x"
    assert result.summary.subject == "Hello"
    assert result.summary.thread_id == SAMPLE_THREAD_ID
    mock_get.assert_awaited_once_with(session, USER_ID, SAMPLE_EMAIL_ID)


@pytest.mark.asyncio
async def test_retrieve_thread_returns_thread_from_repo():
    caller = CallerContext(user_id=USER_ID, email=None, authorization=None)
    session = MagicMock()
    body = MagicMock()
    body.cc = ""
    body.bcc = ""
    body.body_text = "Body"
    body.body_html = ""
    detail_row = EmailDetailRow(
        summary=_summary_orm(),
        body=body,
        thread_id=SAMPLE_THREAD_ID,
    )
    thread_row = ThreadRow(thread_id=SAMPLE_THREAD_ID, messages=[detail_row])

    with patch(
        "services.email_service.get_thread",
        new=AsyncMock(return_value=thread_row),
    ) as mock_get:
        result = await retrieve_thread(caller, session, SAMPLE_EMAIL_ID)

    assert isinstance(result, ThreadResponse)
    assert result.thread_id == SAMPLE_THREAD_ID
    assert len(result.messages) == 1
    assert result.messages[0].body_text == "Body"
    assert result.mailbox_email == "user@example.com"
    mock_get.assert_awaited_once_with(session, USER_ID, SAMPLE_EMAIL_ID)

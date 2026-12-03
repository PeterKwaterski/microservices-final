from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from middleware.internal_auth import CallerContext
from schemas.emails import CreateDraftRequest, DraftResponse, SendDraftResponse
from services.draft_service import create_draft, send_draft
from tests.constants import SAMPLE_DRAFT_ID, SAMPLE_EMAIL_ID, SAMPLE_MESSAGE_ID, USER_ID


pytestmark = pytest.mark.unit


@pytest.mark.asyncio
async def test_create_draft_persists_and_returns_created(sample_create_draft_body):
    caller = CallerContext(user_id=USER_ID, email=None, authorization=None)
    session = MagicMock()
    body = CreateDraftRequest.model_validate(sample_create_draft_body)
    expected = DraftResponse(draft_id=SAMPLE_DRAFT_ID, status="created")

    with patch(
        "services.draft_service.insert_draft",
        new=AsyncMock(return_value=SAMPLE_DRAFT_ID),
        create=True,
    ):
        result = await create_draft(caller, session, body)

    assert result == expected


@pytest.mark.asyncio
async def test_create_draft_not_implemented_by_default(sample_create_draft_body):
    caller = CallerContext(user_id=USER_ID, email=None, authorization=None)
    body = CreateDraftRequest.model_validate(sample_create_draft_body)
    with pytest.raises(NotImplementedError):
        await create_draft(caller, MagicMock(), body)


@pytest.mark.asyncio
async def test_send_draft_queues_and_returns_message_id():
    caller = CallerContext(user_id=USER_ID, email=None, authorization=None)
    session = MagicMock()
    expected = SendDraftResponse(message_id=SAMPLE_MESSAGE_ID, status="queued")

    with patch(
        "services.draft_service.queue_draft_send",
        new=AsyncMock(return_value=expected),
        create=True,
    ):
        result = await send_draft(caller, session, SAMPLE_DRAFT_ID)

    assert result.status == "queued"
    assert result.message_id == SAMPLE_MESSAGE_ID


@pytest.mark.asyncio
async def test_send_draft_not_implemented_by_default():
    caller = CallerContext(user_id=USER_ID, email=None, authorization=None)
    with pytest.raises(NotImplementedError):
        await send_draft(caller, MagicMock(), SAMPLE_DRAFT_ID)
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException

from middleware.internal_auth import CallerContext
from schemas.emails import (
    DraftResponse,
    GeneratedDraftContent,
    GenerateDraftRequest,
    SendDraftResponse,
)
from services.draft_service import create_draft, send_draft
from tests.constants import SAMPLE_DRAFT_ID, SAMPLE_EMAIL_ID, SAMPLE_MESSAGE_ID, SAMPLE_THREAD_ID, USER_ID


pytestmark = pytest.mark.unit


@pytest.mark.asyncio
async def test_create_draft_persists_and_returns_created(sample_create_draft_body):
    caller = CallerContext(user_id=USER_ID, email=None, authorization=None)
    session = MagicMock()
    session.commit = AsyncMock()
    body = GenerateDraftRequest.model_validate(sample_create_draft_body)
    content = GeneratedDraftContent(
        to="to@example.com",
        subject="Draft subject",
        body_text="Draft body",
        reply_id=SAMPLE_EMAIL_ID,
    )
    expected = DraftResponse(draft_id=SAMPLE_DRAFT_ID, status="created")

    with (
        patch(
            "services.draft_service.orchestrator_generate_draft",
            new=AsyncMock(return_value=content),
        ),
        patch(
            "services.draft_service.insert_draft",
            new=AsyncMock(return_value=SAMPLE_DRAFT_ID),
        ),
    ):
        result = await create_draft(caller, session, body)

    assert result == expected


@pytest.mark.asyncio
async def test_send_draft_queues_send():
    caller = CallerContext(user_id=USER_ID, email=None, authorization=None)
    session = MagicMock()
    session.commit = AsyncMock()
    draft = MagicMock()
    draft.send_status = 'idle'

    with (
        patch(
            "services.draft_service.get_draft",
            new=AsyncMock(return_value=draft),
        ),
        patch(
            "services.draft_service.mark_draft_send_queued",
            new=AsyncMock(),
        ),
        patch(
            "services.draft_service.enqueue_draft_send",
            new=AsyncMock(),
        ),
    ):
        result = await send_draft(caller, session, SAMPLE_DRAFT_ID)

    assert result.status == "queued"
    assert result.draft_id == SAMPLE_DRAFT_ID


@pytest.mark.asyncio
async def test_send_draft_not_found():
    caller = CallerContext(user_id=USER_ID, email=None, authorization=None)
    session = MagicMock()

    with patch(
        "services.draft_service.get_draft",
        new=AsyncMock(return_value=None),
    ):
        with pytest.raises(HTTPException) as exc:
            await send_draft(caller, session, SAMPLE_DRAFT_ID)

    assert exc.value.status_code == 404